"""基础统计（纯代码计算，不依赖 LLM）。"""

from collections import Counter
from decimal import Decimal
from statistics import mean, median

from app.models import CompetitorProduct

PRICE_EDGES = [0, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]
BUYER_BANDS = [
    ("≥1万", lambda c: c >= 10000, "#2879ed"),
    ("5千-1万", lambda c: 5000 <= c < 10000, "#4a94f2"),
    ("1千-5千", lambda c: 1000 <= c < 5000, "#70b6ee"),
    ("<1千", lambda c: c < 1000, "#c9b7ef"),
]


def _band_label(lo: int, hi: int | None) -> str:
    return f"{lo}+" if hi is None else f"{lo}-{hi}"


def _percent(part: int, total: int) -> int:
    return round(part / total * 100) if total else 0


def _price_bands(prices: list[Decimal]) -> list[dict]:
    counter: Counter[str] = Counter()
    for price in prices:
        counter[_band_of(price)] += 1
    return [
        {"label": _band_label(PRICE_EDGES[i], PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None),
         "count": counter.get(_band_label(PRICE_EDGES[i], PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None), 0)}
        for i in range(len(PRICE_EDGES))
        if counter.get(_band_label(PRICE_EDGES[i], PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None), 0) > 0
    ]


def _band_of(price: Decimal) -> str:
    value = float(price)
    for i, lo in enumerate(PRICE_EDGES):
        hi = PRICE_EDGES[i + 1] if i + 1 < len(PRICE_EDGES) else None
        if hi is None or value < hi:
            return _band_label(lo, hi)
    return _band_label(PRICE_EDGES[-1], None)


def compute_stats(products: list[CompetitorProduct]) -> dict:
    total = len(products)
    prices = [p.price_yuan for p in products if p.price_yuan is not None]
    sales = [p.sales_count for p in products]

    # 价格带 + 中位数/均值
    bands = _price_bands(prices)
    price_ranges = [{"label": b["label"], "value": _percent(b["count"], total), "count": b["count"]} for b in bands]

    # 竞品整体价格分布 vs 可选价位带（为定位建议服务）
    price_comparison = {
        "bands": price_ranges,
        "median": round(median([float(p) for p in prices]), 2) if prices else None,
        "mean": round(mean([float(p) for p in prices]), 2) if prices else None,
        "min": round(float(min(prices)), 2) if prices else None,
        "max": round(float(max(prices)), 2) if prices else None,
        # 拥挤程度：占比最高的价位带
        "densestBand": max(price_ranges, key=lambda b: b["value"])["label"] if price_ranges else None,
    }

    # 付款人数区间
    buyer_segments = [
        {"label": label, "value": _percent(sum(1 for c in sales if pred(c)), total), "color": color}
        for label, pred, color in BUYER_BANDS
    ]

    # 价格区间的付款人数占比（每个价格带内商品的总付款人数 / 全部付款人数）
    buyer_by_band: Counter[str] = Counter()
    product_by_band: Counter[str] = Counter()
    for p in products:
        if p.price_yuan is None:
            continue
        label = _band_of(p.price_yuan)
        buyer_by_band[label] += p.sales_count
        product_by_band[label] += 1
    total_buyers = sum(buyer_by_band.values())
    price_buyer_distribution = [
        {
            "label": label,
            "buyerCount": buyer_by_band[label],
            "value": _percent(buyer_by_band[label], total_buyers),
            "productCount": product_by_band[label],
        }
        for label in sorted(buyer_by_band.keys(), key=lambda x: int(x.split("-")[0].rstrip("+")))
    ]

    return {
        "total": total,
        "priceRanges": price_ranges,
        "priceMedian": price_comparison["median"],
        "priceMean": price_comparison["mean"],
        "priceMin": price_comparison["min"],
        "priceMax": price_comparison["max"],
        "buyerSegments": buyer_segments,
        "priceBuyerDistribution": price_buyer_distribution,
        "priceComparison": price_comparison,
    }
