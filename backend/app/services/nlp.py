"""评论 NLP：清洗、情感分类、关键词提取、需求归类（词表匹配，可复现）。

品类维度词表存于 category_dimensions 表，按品类动态加载；无词表时用内置默认并回写。
"""

from collections import Counter

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Category, CategoryDimension, ProductReview
from app.services.cleaning import clean_review_text

# 内置通用情感词典（可扩展）
POSITIVE_WORDS = [
    "不错", "好", "满意", "喜欢", "舒服", "舒适", "清晰", "稳定", "轻", "漂亮",
    "好看", "值", "推荐", "完美", "优秀", "棒", "赞", "给力", "惊喜", "合适",
    "耐用", "方便", "顺畅", "安静", "音质好", "低音好", "续航好", "质感好",
]
NEGATIVE_WORDS = [
    "差", "不好", "失望", "差评", "烂", "坏", "坑", "垃圾", "后悔", "差劲",
    "难受", "痛", "问题", "故障", "山寨",
    # 用更精确的词组替代易误判的单字（断/卡/掉/重/磨/假）
    "断连", "断线", "断了", "卡顿", "卡死", "延迟",
    "噪音", "电流声", "底噪", "杂音", "啸叫", "松动",
    "掉线", "掉漆", "太重", "偏重", "磨耳朵", "磨损", "假货", "假冒",
    "音质差", "续航短", "续航差", "电量不行", "不清晰",
]

# 内置通用维度（仅当该品类在库里没有任何维度时作为种子）
DEFAULT_ASPECTS = ["续航", "音质", "降噪", "连接", "舒适", "佩戴", "颜值", "重量", "低音", "通话"]

# 标题卖点词表（用于关键词与卖点提取，新增品类可扩展）
FEATURE_KEYWORDS = [
    "降噪", "蓝牙", "续航", "高音质", "音质", "入耳式", "半入耳式", "骨传导", "开放式",
    "无线", "运动", "超长续航", "华强北", "新款", "防水", "低延迟", "游戏", "通话",
    "舒适", "轻", "充电", "Type-C", "快充", "智能", "触控", "HiFi", "重低音",
]
CATEGORY_FEATURES = {
    "行李箱": "万向轮 前开口 前置 静音 登机 大容量 扩展 密码锁 铝框 拉杆 轻便 加厚 旅行箱".split(),
    "记号笔": "防水 速干 双头 油性 水性 可擦 大容量 勾线 粗头 细头 彩色 黑色 白板笔 荧光笔".split(),
    "充电宝": "快充 自带线 大容量 超薄 小巧 便携 磁吸 无线 数显 3C 充电宝 20000毫安 10000毫安".split(),
}
DEFAULT_RISKS = {
    "续航": ["续航不足", "续航短", "耗电", "电量"],
    "连接": ["断连", "连接不稳", "断断续续", "连不上"],
    "延迟": ["延迟", "卡顿"],
    "音质": ["音质差", "底噪", "杂音", "电流声"],
    "佩戴": ["耳朵疼", "佩戴不适", "夹耳朵", "不舒服"],
    "重量": ["太重", "重量"],
    "做工": ["掉漆", "塑料感", "廉价", "坏了"],
}


def _get_dimensions(category_id: int, dimension_type: str) -> list[str]:
    with SessionLocal() as session:
        rows = list(session.execute(
            select(CategoryDimension.name).where(
                CategoryDimension.category_id == category_id,
                CategoryDimension.dimension_type == dimension_type,
            )
        ).scalars())
    return rows


def _seed_dimensions(category_id: int) -> None:
    """为品类回写默认维度词表（卖点 + 关注点）。"""
    with SessionLocal() as session:
        existing = set(session.execute(
            select(CategoryDimension.name).where(CategoryDimension.category_id == category_id)
        ).scalars())
        additions = []
        for name in DEFAULT_ASPECTS:
            if name not in existing:
                additions.append(CategoryDimension(category_id=category_id, dimension_type="aspect", name=name))
        if additions:
            session.add_all(additions)
            session.commit()


def get_aspects(category_id: int) -> list[str]:
    aspects = _get_dimensions(category_id, "aspect")
    if not aspects:
        _seed_dimensions(category_id)
        aspects = _get_dimensions(category_id, "aspect") or DEFAULT_ASPECTS
    return aspects


def get_risk_rules(category_id: int) -> dict[str, list[str]]:
    # 差评触发词：优先用内置规则；品类维度里的 risk 名作为额外关注标签
    rules = dict(DEFAULT_RISKS)
    for name in _get_dimensions(category_id, "risk"):
        rules.setdefault(name, [name])
    return rules


_NEGATION_CHARS = "不没无勿别"


def classify_sentiment(text: str) -> str:
    pos = sum(1 for w in POSITIVE_WORDS if w in text)
    neg = 0
    for w in NEGATIVE_WORDS:
        start = 0
        while True:
            idx = text.find(w, start)
            if idx == -1:
                break
            # 被否定前缀修饰的负面词不计为负面（如「不差」「没断连」「不掉」）
            if idx == 0 or text[idx - 1] not in _NEGATION_CHARS:
                neg += 1
            start = idx + len(w)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def count_words(words: list[str], text: str) -> Counter:
    c = Counter()
    for w in words:
        if w in text:
            c[w] += text.count(w)
    return c


def compute_title_nlp(titles: list[str], category: str = "") -> dict:
    counter = Counter()
    for title in titles:
        counter.update(count_words(CATEGORY_FEATURES.get(category, FEATURE_KEYWORDS), title or ""))
    return {
        "keywords": [{"label": k, "count": c} for k, c in counter.most_common(8)],
        "highlights": [k for k, _ in counter.most_common(5)],
    }


def compute_review_nlp(reviews: list[str], category_id: int) -> dict:
    aspects = get_aspects(category_id)
    risk_rules = get_risk_rules(category_id)

    cleaned = [clean_review_text(r) for r in reviews]
    cleaned = [c for c in cleaned if c]

    sentiment_counter = Counter()
    aspect_counter = Counter()
    need_counter = Counter()  # 需求标签 = 该关注点被负面提及的次数
    risk_counter = Counter()
    negative_reviews = []

    for idx, content in enumerate(cleaned):
        sentiment = classify_sentiment(content)
        sentiment_counter[sentiment] += 1
        for aspect in aspects:
            if aspect in content:
                aspect_counter[aspect] += 1
        matched = [label for label, words in risk_rules.items() if any(w in content for w in words)]
        for label in matched:
            risk_counter[label] += 1
        if sentiment == "negative":
            for aspect in aspects:
                if aspect in content:
                    need_counter[aspect] += 1
            negative_reviews.append({
                "id": idx,
                "text": content,
                "reason": matched[0] if matched else "综合体验",
            })

    total = len(cleaned)
    max_aspect = max(aspect_counter.values()) if aspect_counter else 1
    review_terms = []
    for idx, (label, cnt) in enumerate(aspect_counter.most_common(6)):
        ratio = cnt / max_aspect
        size = "hero" if ratio >= 0.75 else "large" if ratio >= 0.5 else "medium" if ratio >= 0.3 else "small"
        review_terms.append({"label": label, "size": size, "color": ["green", "blue", "orange", "purple", "lavender"][idx % 5]})

    risks = [{"label": label, "value": round(cnt / total * 100) if total else 0}
             for label, cnt in risk_counter.most_common(6)]
    risk_reasons = [label for label, _ in risk_counter.most_common(8)]

    needs = [{"label": label, "mentions": aspect_counter.get(label, 0), "negative": cnt}
             for label, cnt in need_counter.most_common(8)]

    return {
        "reviewTerms": review_terms,
        "risks": risks,
        "riskReasons": risk_reasons,
        "sentiment": {k: round(v / total * 100) if total else 0 for k, v in sentiment_counter.items()},
        "needs": needs,
        "reviewCount": total,
        "negativeReviews": negative_reviews,
    }
