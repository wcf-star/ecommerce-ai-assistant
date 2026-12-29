import re
from app.api.routes.knowledge import documents
from app.db.session import SessionLocal
from app.models.chat import DemoRecord
from app.services.hybrid import search

TOOLS = {
    "search_knowledge": "检索商品、使用说明和常见问题。query 用关键词。",
    "get_product_info": "查已审核商品的真实参数和功能。query 传商品名和属性。",
    "compare_products": "比较商品，分别按各商品名称调用一次。",
    "get_after_sale_policy": "查询退换、保修等政策。",
    "check_inventory": "仅演示无线蓝牙耳机库存，其他商品不可用。",
    "get_order_status": "查询演示订单，query 必须传用户提供的订单号。",
    "track_logistics": "查询演示物流，query 必须传用户提供的订单号或运单号。",
    "handoff_to_human": "用户要求人工、实际退款赔偿操作或无可靠依据时转人工。",
}
DEMO = {"check_inventory", "get_order_status", "track_logistics"}
SCHEMAS = [{"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                           "required": ["query"], "additionalProperties": False}}}
           for name, desc in TOOLS.items()]


def execute(name, query, context):
    if name in DEMO:
        if name != "check_inventory":
            allowed = ["DEMO-20261225"] + (["DEMO-SF-001"] if name == "track_logistics" else [])
            if not any(code in query.upper() and code in context.upper() for code in allowed):
                return [], "只支持示例订单 DEMO-20261225，请补充演示单号"
        elif not re.search("耳机|演示", context):
            return [], "请确认商品名称，当前仅支持无线蓝牙耳机演示库存"
        with SessionLocal() as db:
            record = db.get(DemoRecord, name)
            return ([{"id": name, **record.data}] if record else []), "演示业务表"
    with SessionLocal() as db:
        rows = list(documents(db, active_only=True))
    hits, mode = search(query, rows)
    if name in ("get_product_info", "compare_products"):
        hits = [h for h in hits if h["taskId"]]
    unique = {}
    for hit in hits:
        unique.setdefault((hit["title"], hit["snippet"]), hit)
    hits = list(unique.values())
    return [dict(id=h["id"], taskId=h["taskId"], title=h["title"], text=h["snippet"],
                 score=h["score"], version=h["version"]) for h in hits[:3]], mode
