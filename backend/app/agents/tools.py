from app.agents.registry import SKILLS
import re
import json
from sqlalchemy import select
from app.models import Category
from app.services.market import build_analysis
from app.api.routes.knowledge import documents
from app.db.session import SessionLocal
from app.models.chat import DemoRecord
from app.services.hybrid import search
from app.services.official_rules import lookup
from app.services.retrieval import rank

TOOLS = {
    "search_knowledge": "检索商品、使用说明和常见问题。query 用关键词。",
    "get_product_info": "查已审核商品的真实参数和功能。query 传商品名和属性。",
    "analyze_market": "市场分析和运营策略，query 传品类名。",
    "analyze_pricing": "分析价格带和付款表现，query 传品类名。",
    "compare_products": "比较同品类竞品的价格、卖点与付款表现。",
    "search_platform_rules": "实时检索淘宝或天猫官方协议。query 仅传用户指定的平台和具体事项关键词，不得猜测平台。",
    "operation_advice": "通用运营策略、文案优化和推广建议。",
    "get_after_sale_policy": "查询退换、保修等政策。",
    "check_inventory": "仅演示无线蓝牙耳机库存，其他商品不可用。",
    "get_order_status": "查询演示订单，query 必须传用户提供的订单号。",
    "track_logistics": "查询演示物流，query 必须传用户提供的订单号或运单号。",
    "handoff_to_human": "用户要求人工、实际退款赔偿操作或无可靠依据时转人工。",
}
DEMO = {"check_inventory", "get_order_status", "track_logistics"}
for tool, (label, description, _) in SKILLS.items():
    TOOLS[tool] += f" 技能：{label}，适用于{description}。"
SCHEMAS = [{"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                           "required": ["query"], "additionalProperties": False}}}
           for name, desc in TOOLS.items()]


def wants_plan(question):
    if re.search("简短|简要|一句话|简述|只说|简洁|简略", question):
        return False
    return bool(re.search(r"新品.{0,6}(?:怎么|如何|怎样)推广|(?:怎么|如何|怎样)推广新品|推广方案|运营方案|推广计划|从零|从0到1|完整流程|详细策略|新品推广[？?。]*$", question))


def plan_excerpts(content, budget=8000):
    """Share context across chapters and subsections instead of taking only the first match."""
    chapters = re.split(r"(?m)(?=^##\s+)", content)
    chapters = [c.strip() for c in chapters if c.strip()][:16]
    limit = budget // max(1, len(chapters)) - 2
    excerpts = []
    for chapter in chapters:
        if len(chapter) <= limit:
            excerpts.append(chapter)
            continue
        sections = re.split(r"(?m)(?=^###\s+)", chapter)[:9]
        heading = sections.pop(0) if len(sections) > 1 else ""
        prefix = heading.strip()[:100]
        size = (limit - len(prefix)) // len(sections) - 3
        excerpts.append(prefix + "\n" + "\n".join(
            s.strip()[:size] + ("…" if len(s.strip()) > size else "") for s in sections))
    return "\n\n".join(excerpts)


def execute(name, query, context, product=None, analysis=None):
    if name in ("analyze_market", "analyze_pricing", "compare_products"):
        with SessionLocal() as db:
            categories = list(db.scalars(select(Category.name)))
        category = product.get("category") if product else next(
            (c for c in categories if c in query), None)
        if not category:
            category = max(categories, key=context.rfind, default=None)
            if not category or category not in context:
                category = None
        if not category or category not in categories:
            return [], "请选择品类：" + "、".join(categories)
        data = analysis(category) if analysis else build_analysis(category, persist=False)
        if not data["total"]:
            return [], "暂无品类样本"
        evidence = {"样本量":data["total"], "价格带付款分布":data["priceBuyerDistribution"],
                    "价格中位数":data["stats"].get("priceMedian"), "评价需求":data["nlp"]["needs"][:4]}
        if name == "analyze_market":
            evidence.update(市场概况=data["findings"], 评价风险=data["risks"][:4])
        if name == "analyze_pricing":
            evidence.update(商品分布=data["priceRanges"], 测试参考=data["strategy"].get("priceBasis"))
        if name == "compare_products":
            evidence["付款人数前五竞品"] = [{k:r[k] for k in ("id","name","price","buyerCount","highlights")}
                for r in sorted(data["products"], key=lambda r:-(r["buyerCount"] or 0))[:5]]
        label = {"analyze_market":"市场分析","analyze_pricing":"定价分析","compare_products":"竞品对比"}[name]
        return [{"id":name+":"+category, "title":category+" · "+label,
                 "text":json.dumps(evidence, ensure_ascii=False, indent=2)}], "本地竞品数据"
    if name == "operation_advice":
        with SessionLocal() as db:
            guides = [r for r in documents(db, active_only=True) if r["category"] == "运营策略"]
        question = context.split("\n")[-1]
        broad = wants_plan(question)
        matches = rank(query, guides) or rank(question, guides)
        if broad and "新品" in question and "推广" in question:
            matches = rank("新品推广", guides) or matches
        if not matches and re.search("运营策略|运营方案|运营建议", query):
            matches = rank("新品推广", guides)[:1] + rank("转化率", guides)[:1]
        if matches:
            return [dict(id=r["id"], title=r["title"],
                         text=plan_excerpts(r["content"]) if broad else
                         (r["content"] if len(r["content"]) <= 1200 else r["snippet"]), score=r["score"])
                    for r in matches[:2]], "运营策略知识库"
        return [{"id":name, "title":"运营分析方法（建议）", "text":
                 "按目标人群、场景、流量、转化、复购拆解问题，提出可测试的文案或运营方案。明确假设、对照组和观察指标。禁止虚构数据或引用未经核实的平台规则。"}], "运营方法"
    if product and name == "check_inventory":
        return [], "自有商品没有接入实时库存"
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
    task_id = product["id"] if product else None
    if name == "get_product_info" and not product:
        return [], "请先选择商品"
    if name in ("search_platform_rules", "get_after_sale_policy"):
        task_id = None
    rows = [r for r in rows if r["taskId"] == task_id and (not task_id or r["version"] == product["version"])]
    scope = f"task-{task_id}"
    if name == "search_platform_rules":
        official, status = lookup(query, context.split("\n")[-1])
        if official:
            return official, status
        rows = [r for r in rows if "平台规则" in r["category"] or "平台规则" in r["title"]]
        scope = "rules"
    hits, mode = search(query, rows, scope)
    if name == "search_platform_rules" and not hits:
        return [{"id":"rules-missing","title":"规则检索结果","text":"官方检索：" + status + "，未获得匹配条款。本地也没有匹配规则。请核实官方规则原文和生效日期，不能断言平台要求。"}], "未命中"
    if name == "get_product_info" and not hits:
        hits = [dict(r, snippet=r["content"][:800], score=None) for r in rows]
    unique = {}
    for hit in hits:
        unique.setdefault((hit["title"], hit["snippet"]), hit)
    hits = list(unique.values())
    return [dict(id=h["id"], taskId=h["taskId"], title=h["title"], text=(f"{status}，以下仅为本地资料：" if name == "search_platform_rules" else "") + h["snippet"],
                 score=h["score"], version=h["version"]) for h in hits[:3]], mode
