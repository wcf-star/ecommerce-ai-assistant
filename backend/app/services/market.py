"""市场分析：把竞品商品与评价算成前端 MarketView 需要的 analysis 结构。

当前为「可复现」的规则版实现（关键词/风险用词表匹配），后续可替换为模型抽取。
"""

from collections import Counter
from datetime import datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Category, CompetitorProduct, ProductReview

# 标题特征词：用于关键词与卖点提取。新增品类时可扩展此表。
FEATURE_KEYWORDS = [
    "降噪", "蓝牙", "续航", "高音质", "音质", "入耳式", "半入耳式", "骨传导", "开放式",
    "无线", "运动", "超长续航", "华强北", "新款", "防水", "低延迟", "游戏", "通话",
    "舒适", "轻", "充电", "Type-C", "快充", "智能", "触控", "HiFi", "重低音",
]

# 评价关注点：用于词云
REVIEW_ASPECTS = [
    "续航", "音质", "降噪", "连接", "舒适", "佩戴", "颜值", "重量", "低音",
    "延迟", "通话", "性价比", "质感", "包装", "物流",
]

# 差评规则：风险标签 -> 触发词
RISK_RULES = {
    "续航": ["续航不足", "续航短", "耗电", "电量"],
    "连接": ["断连", "连接不稳", "断断续续", "连不上"],
    "延迟": ["延迟", "卡顿", "不同步"],
    "音质": ["音质差", "底噪", "杂音", "电流声"],
    "佩戴": ["耳朵疼", "佩戴不适", "夹耳朵", "不舒服"],
    "重量": ["太重", "重量"],
    "做工": ["掉漆", "塑料感", "廉价", "坏了"],
}

PRICE_EDGES = [0, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]
TERM_COLORS = ["green", "blue", "orange", "purple", "lavender"]


def _band_label(lo: int, hi: int | None) -> str:
    return f"{lo}+" if hi is None else f"{lo}-{hi}"


def _percent(part: int, total: int) -> int:
    return round(part / total * 100) if total else 0


def _format_price(price) -> str:
    return f"{float(price):,.2f}"


def _format_buyers(count: int) -> str:
    if count >= 10000:
        return f"{count / 10000:.1f} 万"
    return f"{count:,}"


def _count_in_text(keywords: list[str], text: str) -> Counter:
    counter = Counter()
    if text:
        for kw in keywords:
            counter[kw] += text.count(kw)
    return counter


def build_analysis(category_name: str) -> dict:
    with SessionLocal() as session:
        category = session.execute(
            select(Category).where(Category.name == category_name)
        ).scalar_one_or_none()

        products: list[CompetitorProduct] = []
        review_contents: list[str] = []
        if category is not None:
            products = list(session.execute(
                select(CompetitorProduct)
                .where(CompetitorProduct.category_id == category.id)
                .order_by(CompetitorProduct.rank)
            ).scalars())
            review_contents = list(session.execute(
                select(ProductReview.content)
                .join(CompetitorProduct, ProductReview.product_id == CompetitorProduct.id)
                .where(CompetitorProduct.category_id == category.id)
            ).scalars())
            review_contents = [c for c in review_contents if c]

    total = len(products)

    # 价格带
    price_counter: Counter[str] = Counter()
    for p in products:
        for i, lo in enumerate(PRICE_EDGES):
            hi = PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None
            if hi is None or float(p.price_yuan) < hi:
                price_counter[_band_label(lo, hi)] += 1
                break
    price_ranges = [
        {"label": label, "value": _percent(price_counter.get(label, 0), total)}
        for i, lo in enumerate(PRICE_EDGES)
        if price_counter.get(label := _band_label(
            lo, PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None
        ), 0) > 0
    ]

    # 付款人数分档
    buyer_segments = [
        {"label": "≥1万", "value": _percent(sum(1 for p in products if p.sales_count >= 10000), total), "color": "#2879ed"},
        {"label": "1千-1万", "value": _percent(sum(1 for p in products if 1000 <= p.sales_count < 10000), total), "color": "#70b6ee"},
        {"label": "<1千", "value": _percent(sum(1 for p in products if p.sales_count < 1000), total), "color": "#c9b7ef"},
    ]

    # 关键词 / 卖点（标题）
    kw_counter: Counter[str] = Counter()
    for p in products:
        kw_counter.update(_count_in_text(FEATURE_KEYWORDS, p.title))
    keywords = [{"label": k, "count": c} for k, c in kw_counter.most_common(8)]
    highlights = [k for k, _ in kw_counter.most_common(5)]

    # 词云 + 风险（评价）
    aspect_counter: Counter[str] = Counter()
    for content in review_contents:
        for aspect in REVIEW_ASPECTS:
            if aspect in content:
                aspect_counter[aspect] += 1

    risk_counter: Counter[str] = Counter()
    for content in review_contents:
        for label, words in RISK_RULES.items():
            if any(w in content for w in words):
                risk_counter[label] += 1

    max_aspect = max(aspect_counter.values()) if aspect_counter else 1
    review_terms = []
    for idx, (label, cnt) in enumerate(aspect_counter.most_common(6)):
        ratio = cnt / max_aspect
        if ratio >= 0.75:
            size = "hero"
        elif ratio >= 0.5:
            size = "large"
        elif ratio >= 0.3:
            size = "medium"
        else:
            size = "small"
        review_terms.append({"label": label, "size": size, "color": TERM_COLORS[idx % len(TERM_COLORS)]})

    risk_total = len(review_contents)
    risks = [
        {"label": label, "value": _percent(cnt, risk_total)}
        for label, cnt in risk_counter.most_common(3)
    ]
    risk_reasons = [label for label, _ in risk_counter.most_common(6)]

    # 结论
    findings = []
    if price_ranges:
        top_band = max(price_ranges, key=lambda b: b["value"])
        findings.append(f"价格集中在 {top_band['label']} 元区间，占比约 {top_band['value']}%。")
    top_buyers = buyer_segments[0]
    findings.append(f"头部商品「付款人数 ≥ 1 万」占比约 {top_buyers['value']}%。")
    if highlights:
        findings.append("高频卖点：" + "、".join(highlights[:3]) + "。")

    # 商品列表
    products_out = []
    for p in products:
        per_kw = _count_in_text(FEATURE_KEYWORDS, p.title)
        top = [k for k, _ in per_kw.most_common(3)]
        products_out.append({
            "id": p.id,
            "name": p.title,
            "price": _format_price(p.price_yuan),
            "buyers": _format_buyers(p.sales_count),
            "category": category.name if category else category_name,
            "highlights": "、".join(top) or "—",
        })

    return {
        "total": total,
        "updatedAt": datetime.now().strftime("%m-%d %H:%M"),
        "priceRanges": price_ranges,
        "buyerSegments": buyer_segments,
        "findings": findings,
        "keywords": keywords,
        "highlights": highlights,
        "reviewTerms": review_terms,
        "risks": risks,
        "riskReasons": risk_reasons,
        "products": products_out,
    }
