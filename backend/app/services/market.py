"""市场分析：编排统计、NLP、机会分析，输出前端 analysis 结构并持久化统计。"""

from collections import Counter
from datetime import datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Category, CompetitorProduct, MarketStats, ProductReview
from app.services.nlp import CATEGORY_FEATURES, FEATURE_KEYWORDS, count_words, compute_review_nlp, compute_title_nlp
from app.services.opportunity import build_opportunity
from app.services.stats import compute_stats


def _format_price(price) -> str:
    return f"{float(price):,.2f}"


def _format_buyers(count: int) -> str:
    if count >= 10000:
        return f"{count / 10000:.1f} 万"
    return f"{count:,}"


def _title_hits(title: str | None, category: str) -> Counter:
    return count_words(CATEGORY_FEATURES.get(category, FEATURE_KEYWORDS), title or "")


def load_category_data(category_name: str) -> tuple[Category | None, list[CompetitorProduct], list[str]]:
    with SessionLocal() as session:
        category = session.execute(
            select(Category).where(Category.name == category_name)
        ).scalar_one_or_none()
        if category is None:
            return None, [], []
        products = list(session.execute(
            select(CompetitorProduct)
            .where(CompetitorProduct.category_id == category.id)
            .order_by(CompetitorProduct.rank)
        ).scalars())
        reviews = list(session.execute(
            select(ProductReview.content)
            .join(CompetitorProduct, ProductReview.product_id == CompetitorProduct.id)
            .where(CompetitorProduct.category_id == category.id)
        ).scalars())
    return category, products, [c for c in reviews if c]


def _persist_stats(category_id: int, payload: dict) -> int:
    with SessionLocal() as session:
        session.execute(select(Category.id).where(Category.id == category_id).with_for_update())
        latest = session.scalar(select(MarketStats).where(MarketStats.category_id == category_id)
                                .order_by(MarketStats.version.desc()).limit(1))
        if latest and latest.payload == payload:
            return latest.id
        version = latest.version + 1 if latest else 1
        record = MarketStats(category_id=category_id, version=version, payload=payload)
        session.add(record)
        session.commit()
        return record.id


def get_product_detail(product_id: int) -> dict | None:
    with SessionLocal() as session:
        product = session.execute(
            select(CompetitorProduct).where(CompetitorProduct.id == product_id)
        ).scalar_one_or_none()
        if product is None:
            return None

        reviews = list(session.execute(
            select(ProductReview)
            .where(ProductReview.product_id == product.id)
            .order_by(ProductReview.review_date.desc(), ProductReview.id.desc())
        ).scalars())
        category = session.execute(
            select(Category).where(Category.id == product.category_id)
        ).scalar_one_or_none()

    return {
        "id": product.id,
        "sourceItemId": product.source_item_id,
        "rank": product.rank,
        "name": product.title,
        "subTitle": product.sub_title,
        "price": _format_price(product.price_yuan),
        "priceDesc": product.price_desc,
        "buyers": product.sales_count,
        "buyersRaw": product.sales_count_raw,
        "shopName": product.shop_name,
        "category": category.name if category else "",
        "mainImage": f"/storage/{product.main_image_local}" if product.main_image_local else None,
        "mainImageOriginal": product.main_image_original,
        "itemUrl": product.item_url,
        "reviewTotal": product.review_total,
        "reviewCountFuzzy": product.review_count_fuzzy,
        "tags": product.tags or [],
        "reviews": [
            {
                "id": review.id,
                "user": review.user,
                "date": review.review_date,
                "sku": review.sku,
                "content": review.content,
                "photos": review.photos or [],
                "sellerReply": review.seller_reply,
                "appendComment": review.append_comment,
            }
            for review in reviews
        ],
    }


def _findings(stats: dict, title_nlp: dict) -> list[str]:
    findings = []
    bands = stats.get("priceRanges") or []
    if bands:
        top = max(bands, key=lambda b: b["value"])
        findings.append(f"价格集中在 {top['label']} 元区间，占比约 {top['value']}%。")
    if stats.get("priceMedian") is not None:
        findings.append(f"价格中位数 {stats['priceMedian']} 元，均值 {stats['priceMean']} 元。")
    top_buyers = (stats.get("buyerSegments") or [{}])[0]
    findings.append(f"头部商品「{top_buyers.get('label', '≥1万')}」占比约 {top_buyers.get('value', 0)}%。")
    highlights = title_nlp.get("highlights") or []
    if highlights:
        findings.append("高频卖点：" + "、".join(highlights[:3]) + "。")
    return findings


def build_analysis(category_name: str, *, persist=True) -> dict:
    category, products, reviews = load_category_data(category_name)

    empty = {
        "total": 0,
        "updatedAt": datetime.now().strftime("%m-%d %H:%M"),
        "priceRanges": [], "buyerSegments": [], "findings": [],
        "keywords": [], "highlights": [], "reviewTerms": [], "risks": [], "riskReasons": [],
        "products": [], "strategy": {}, "stats": {}, "nlp": {},
    }
    if category is None or not products:
        return empty

    stats = compute_stats(products)
    title_nlp = compute_title_nlp([p.title for p in products], category_name)
    review_nlp = compute_review_nlp(reviews, category.id)
    strategy = build_opportunity(stats, title_nlp, review_nlp, products, category_name)

    payload = {**stats, **title_nlp, **review_nlp, "strategy": strategy}
    analysis_id = _persist_stats(category.id, payload) if persist else None

    products_out = []
    for p in products:
        top = [k for k, _ in _title_hits(p.title, category_name).most_common(3)]
        products_out.append({
            "id": p.id,
            "name": p.title,
            "price": _format_price(p.price_yuan) if p.price_yuan is not None else "—",
            "buyers": _format_buyers(p.sales_count),
            "buyerCount": p.sales_count,
            "category": category.name,
            "highlights": "、".join(top) or "—",
            "image": f"/storage/{p.main_image_local}" if p.main_image_local else None,
        })

    return {
        "analysisId": analysis_id,
        "total": stats["total"],
        "updatedAt": datetime.now().strftime("%m-%d %H:%M"),
        "priceRanges": stats["priceRanges"],
        "buyerSegments": stats["buyerSegments"],
        "priceBuyerDistribution": stats["priceBuyerDistribution"],
        "findings": _findings(stats, title_nlp),
        "keywords": title_nlp["keywords"],
        "highlights": title_nlp["highlights"],
        "reviewTerms": review_nlp["reviewTerms"],
        "risks": review_nlp["risks"],
        "riskReasons": review_nlp["riskReasons"],
        "negativeReviews": review_nlp["negativeReviews"],
        "products": products_out,
        "strategy": strategy,
        "stats": stats,
        "nlp": review_nlp,
    }
