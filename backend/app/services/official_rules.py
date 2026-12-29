"""只向固定官方地址发 GET，不发送用户问题或商品内容。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html import unescape
import re

import httpx
from app.services.retrieval import rank

ROOT = "https://terms.alicdn.com/legal-agreement/terms/"
PAGES = [
    ("淘宝", "消费者保障服务协议", "suit_bu1_taobao/suit_bu1_taobao201709261344_28562.html"),
    ("淘宝", "淘宝网卖家服务协议", "suit_bu1_taobao/suit_bu1_taobao201908081502_44434.html"),
    ("天猫", "天猫商户服务协议", "TD/TD201609271722_89275.html"),
]


def read_page(page):
    platform, title, path = page
    try:
        response = httpx.get(ROOT + path, timeout=4, follow_redirects=False)
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    html = re.sub(r"<(script|style|head)\b[^>]*>.*?</\1>", "", response.text, flags=re.I | re.S)
    html = re.sub(r"</(?:p|div|li|tr)>|<br\s*/?>", "\n", html, flags=re.I)
    body = re.sub(r"[^\S\n]+", "", unescape(re.sub(r"<[^>]+>", "", html)))
    if title not in body or len(body) < 800:
        return None
    return dict(id="official-" + path.split("/")[-1], title=platform + " · " + title,
                content=body, url=ROOT + path, updatedAt=datetime.now().astimezone().isoformat(timespec="seconds"))


def lookup(query, context):
    if re.search("京东|抖音|拼多多|快手|小红书", context) and not re.search("淘宝|天猫", context):
        return [], "该平台不在官方检索范围"
    platforms = [p for p in ("淘宝", "天猫") if p in context] or [p for p in ("淘宝", "天猫") if p in query]
    if not platforms:
        return [], "请明确淘宝或天猫"
    topic = re.sub(r"请问|请|查询|搜索|检索|淘宝网?|天猫|官方|平台|规则|政策|最新|关于|核实|有哪些|[的？?]", "", query).strip()
    topic = topic.replace("7天", "七天")
    if len(topic) < 2:
        return [], "请补充具体规则事项"
    pages = [page for page in PAGES if page[0] in platforms]
    with ThreadPoolExecutor(max_workers=len(pages)) as pool:
        rows = list(filter(None, pool.map(read_page, pages)))
    hits = []
    for row in rank(topic, rows):
        if row["score"] < 0.35:
            continue
        hits.append(dict(id=row["id"], title=row["title"], url=row["url"], score=row["score"],
                         text=f"官方协议实时检索，查询时间 {row['updatedAt']}，不代表生效日期。\n{row['snippet']}\n原文：{row['url']}"))
    return hits, f"官方协议读取 {len(rows)}/{len(pages)}"
