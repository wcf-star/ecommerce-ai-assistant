"""市场机会：把统计结果与评论分析关联，形成产品机会建议。"""

from statistics import median, quantiles
from app.services.stats import _band_of
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import CompetitorProduct

PRODUCT_FORMS = {
    "入耳式": ["入耳式", "入耳"],
    "半入耳式": ["半入耳式", "半入耳"],
    "开放式": ["开放式", "开放"],
    "骨传导": ["骨传导", "气骨传导"],
    "耳夹式": ["耳夹式", "耳夹", "夹耳"],
    "头戴式": ["头戴式", "头戴"],
}


CATEGORY_FORMS = {
    "行李箱": ["前开口", "前置", "铝框", "拉链", "登机", "托运"],
    "记号笔": ["白板笔", "荧光笔", "马克笔", "勾线笔", "双头", "油性", "水性"],
    "充电宝": ["磁吸", "自带线", "无线", "超薄", "迷你", "大容量"],
}


def extract_product_form(title: str | None, category: str = "") -> str:
    if not title:
        return "其他"
    if category in CATEGORY_FORMS:
        return next((f for f in CATEGORY_FORMS[category] if f in title), "其他")
    for form, keywords in PRODUCT_FORMS.items():
        if any(k in title for k in keywords):
            return form
    return "其他"


def compare_forms(products: list["CompetitorProduct"], category: str = "") -> list[dict]:
    buckets: dict[str, list[float]] = {}
    for p in products:
        form = extract_product_form(p.title, category)
        if p.price_yuan is not None:
            buckets.setdefault(form, []).append(float(p.price_yuan))
    return [
        {
            "form": form,
            "count": len(prices),
            "medianPrice": round(median(prices), 2),
            "minPrice": round(min(prices), 2),
            "maxPrice": round(max(prices), 2),
        }
        for form, prices in sorted(buckets.items(), key=lambda kv: -len(kv[1]))
    ]


def recommend_price_band(products):
    """以付款需求为主，限制单款爆品对结果的影响。"""
    valid = [p for p in products if p.price_yuan and p.price_yuan > 0 and (p.sales_count or 0) > 0]
    if len(valid) < 3:
        return None
    cap = quantiles([p.sales_count for p in valid], n=4, method="inclusive")[2]
    groups = {}
    for p in valid:
        groups.setdefault(_band_of(p.price_yuan), []).append(p)
    total = sum(p.sales_count for p in valid)
    # 至少三款成交样本；同等需求下优先典型付款人数高、价格低的区间。
    candidates = [g for g in groups.values() if len(g) >= 3]
    if not candidates:
        return None
    group = max(candidates, key=lambda g: (sum(min(p.sales_count, cap) for p in g),
                                            median(p.sales_count for p in g), -min(p.price_yuan for p in g)))
    buyers = sum(p.sales_count for p in group)
    if buyers < total * 0.1:
        return None
    prices = sorted(float(p.price_yuan) for p in group)
    weights = [(float(p.price_yuan), min(p.sales_count, cap)) for p in sorted(group, key=lambda x:x.price_yuan)]
    half = sum(w for _, w in weights) / 2
    for center, weight in weights:
        half -= weight
        if half <= 0:
            break
    return {"label": _band_of(group[0].price_yuan), "count": len(group),
            "buyerShare": round(100 * buyers / total, 1), "medianBuyers": median(p.sales_count for p in group),
            "testPrice": center, "medianPrice": round(median(prices), 2)}


def build_opportunity(stats: dict, title_nlp: dict, review_nlp: dict,
                      products: list["CompetitorProduct"], category: str = "") -> dict:
    needs = review_nlp.get("needs") or []
    forms = compare_forms(products, category)
    band = recommend_price_band(products)
    points = [h for h in title_nlp.get("highlights", []) if h not in (category, "新款")]
    specific = [n for n in needs if n["label"] not in ("充电", "质量", "速度", "电量")]
    top_need = next(iter(specific or needs), None)
    label = top_need["label"] if top_need else (points[0] if points else "使用体验")
    priority = "优先验证" if top_need and top_need["negative"] >= 10 else "待验证"
    price_range = f"{band['label']} 元" if band else "样本不足"
    reasons = []
    if top_need:
        reasons.append(f"「{label}」在 {top_need['mentions']} 条评价中出现，其中 {top_need['negative']} 条为负面评价")
    if band:
        reasons.append(f"{band['label']} 元有 {band['count']} 款成交样本，付款人数占 {band['buyerShare']:g}%")
        reasons.append(f"该档单品付款人数中位数 {band['medianBuyers']:g}，标价中位数 {band['medianPrice']:g} 元")
    demand = {}
    for product in products:
        if not band or product.price_yuan is None or _band_of(product.price_yuan) != band["label"]:
            continue
        form = extract_product_form(product.title, category)
        if form != "其他" and product.sales_count:
            demand[form] = demand.get(form, 0) + product.sales_count
    product_form = " / ".join(sorted(demand, key=demand.get, reverse=True)[:2]) or "待验证"
    core_selling_points = "、".join(list(dict.fromkeys([label] + points))[:3])
    summary = f"先验证消费者对{label}的实际需求，再按同价位竞品做对比测试。"
    scenarios = {
        "充电宝": "通勤用户可在同容量下比较重量和充电速度，验证轻便款能否提高加购率，再决定是否加价。",
        "记号笔": "先统一单支与套装的比价口径，再用不同材质上的书写、擦拭测试验证防水与耐用性。",
        "行李箱": "同尺寸下对比满载拉链开合和轮子耐用性，结合退换率判断是否值得增加成本。",
        "无线蓝牙耳机": "通勤场景下对比人声清晰度与长时间佩戴舒适度，先测试基础款，再验证降噪溢价。",
    }
    summary = scenarios.get(category, summary)
    if not top_need:
        summary = "评价证据有限，先核实用户需求，再测试卖点和价格。"
    return {
        "opportunityRank": "TOP1",
        "opportunityTitle": f"优先验证「{label}」体验",
        "priority": priority,
        "opportunitySummary": summary,
        "recommendedPriceRange": price_range,
        "priceBasis": f"先测 {band['testPrice']:g} 元左右，结合成本和转化率调整" if band else "付款数据不足，暂不建议定价",
        "opportunityReasons": reasons or ["数据样本有限，建议补充更多竞品后复核"],
        "productForm": product_form,
        "coreSellingPoints": core_selling_points or "待定",
        "pricePositioning": price_range,
        # 结构化数据，供报告生成与追溯
        "topNeeds": needs[:3],
        "productForms": forms,
        "recommendedBand": band,
    }
