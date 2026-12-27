"""数据清洗：价格异常、空标题、无效评价、付款人数格式统一。"""

import re
from decimal import Decimal, InvalidOperation


def parse_sales_count(raw: str | None) -> int:
    """统一付款人数格式：'8000+人付款' -> 8000，'6万+人付款' -> 60000，'1.2万+' -> 12000。"""
    if raw is None or not str(raw).strip():
        raise ValueError("付款人数为空")
    text = str(raw).strip()
    if "万" in text:
        m = re.match(r"([\d.]+)\s*万", text)
        if m:
            return int(Decimal(m.group(1)) * 10000)
        raise ValueError(f"无法解析万级付款人数: {raw!r}")
    m = re.search(r"(\d+)", text)
    if m:
        return int(m.group(1))
    raise ValueError(f"无法解析付款人数: {raw!r}")


def to_price(value) -> Decimal:
    """价格统一为 Decimal；无法解析或为负时抛异常。"""
    price = Decimal(str(value))
    if price < 0:
        raise ValueError(f"价格为负: {value}")
    return price


def is_valid_title(title: str | None) -> bool:
    """空标题 / 纯空白 / 过短标题判定为无效。"""
    return bool(title) and len(str(title).strip()) >= 4


def is_valid_review(content: str | None) -> bool:
    """过滤无效评价：空、纯符号/数字、过短。"""
    if not content:
        return False
    text = str(content).strip()
    if len(text) < 2:
        return False
    # 去掉所有非中文/字母/数字后仍为空 => 纯符号或纯 emoji，视为无效
    meaningful = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", text)
    return len(meaningful) >= 2


def is_price_outlier(prices: list[Decimal], price: Decimal) -> bool:
    """用 IQR（四分位距）判定价格是否异常。少于 4 个样本时只做非负校验。"""
    if len(prices) < 4:
        return price < 0
    sorted_prices = sorted(float(p) for p in prices)
    q1 = sorted_prices[len(sorted_prices) // 4]
    q3 = sorted_prices[len(sorted_prices) * 3 // 4]
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return float(price) < lower or float(price) > upper


def clean_review_text(content: str | None) -> str:
    """评论清洗：去首尾空白、压缩重复空白与重复换行。"""
    if not content:
        return ""
    text = re.sub(r"\s+", " ", str(content)).strip()
    return text


def extract_price_num(value) -> Decimal | None:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
