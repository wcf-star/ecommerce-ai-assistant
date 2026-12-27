"""市场机会：把统计结果与评论分析关联，形成产品机会建议。"""

from statistics import median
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


def extract_product_form(title: str | None) -> str:
    if not title:
        return "其他"
    for form, keywords in PRODUCT_FORMS.items():
        if any(k in title for k in keywords):
            return form
    return "其他"


def compare_forms(products: list["CompetitorProduct"]) -> list[dict]:
    buckets: dict[str, list[float]] = {}
    for p in products:
        form = extract_product_form(p.title)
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


def recommend_price_band(price_comparison: dict) -> dict | None:
    """在可选价位带里挑一个竞争相对不拥挤的（商品数最少，优先低价带）。"""
    bands = price_comparison.get("bands") or []
    if not bands:
        return None
    min_count = min(b["count"] for b in bands)
    candidates = [b for b in bands if b["count"] == min_count]
    return min(candidates, key=lambda b: int(b["label"].split("-")[0].rstrip("+")))


def build_opportunity(stats: dict, title_nlp: dict, review_nlp: dict,
                      products: list["CompetitorProduct"]) -> dict:
    needs = review_nlp.get("needs") or []
    top_need = needs[0] if needs else {"label": "综合体验", "mentions": 0, "negative": 0}
    forms = compare_forms(products)
    band = recommend_price_band(stats.get("priceComparison") or {})
    highlights = title_nlp.get("highlights") or []

    # 优先级：头部需求负面提及多则高优先级
    priority = "高优先级" if top_need.get("negative", 0) >= 10 else "中优先级"

    price_range = f"{band['label']} 元" if band else "待定"

    reasons = []
    if top_need.get("label"):
        reasons.append(
            f"用户对「{top_need['label']}」关注度高（提及 {top_need.get('mentions', 0)} 次，负面 {top_need.get('negative', 0)} 次）"
        )
    if forms:
        least = min(forms, key=lambda f: f["count"])
        reasons.append(
            f"「{least['form']}」形态竞品数量少（{least['count']} 款），存在差异化空间"
        )
    if band:
        reasons.append(f"「{band['label']} 元」价位带竞品密度较低，适合切入")

    least_forms = sorted(forms, key=lambda f: f["count"])[:2]
    product_form = " / ".join(f["form"] for f in least_forms) if forms else "待定"
    core_selling_points = "、".join(([top_need["label"]] if top_need.get("label") else []) + highlights[:2])

    return {
        "opportunityRank": "TOP1",
        "opportunityTitle": f"「{top_need['label']}」改善型产品机会",
        "priority": priority,
        "opportunitySummary": f"用户关注度高、竞品在「{top_need['label']}」方面仍有改善空间",
        "recommendedPriceRange": price_range,
        "priceBasis": f"基于 {stats.get('total', 0)} 款竞品的价格分布统计",
        "opportunityReasons": reasons or ["数据样本有限，建议补充更多竞品后复核"],
        "productForm": product_form,
        "coreSellingPoints": core_selling_points or "待定",
        "pricePositioning": price_range,
        # 结构化数据，供报告生成与追溯
        "topNeeds": needs[:3],
        "productForms": forms,
        "recommendedBand": band,
    }
