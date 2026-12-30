"""Bounded, conversation-local context. Historical statements are never evidence."""
import re


TOPICS = {
    "预算": r"预算|经费|投放上限",
    "人群": r"人群|受众|面向|目标客户|用户群",
    "平台": r"平台|淘宝|天猫|京东|拼多多|抖音|快手|小红书",
    "品类": r"品类|类目",
    "目标": r"目标是|运营目标|推广目标",
}


def conversation_context(messages):
    recent = [{"user": bool(m.get("user")), "text": (m.get("text") or "")[:500]}
              for m in messages[-10:]]
    # Keep the latest matching user clause per topic, including corrections.
    constraints = {}
    for m in reversed(messages):
        if not m.get("user"):
            continue
        for clause in reversed(re.split(r"[。！？；\n]", m.get("text") or "")):
            for key, pattern in TOPICS.items():
                if key not in constraints and re.search(pattern, clause):
                    constraints[key] = clause.strip()[:200]
        if len(constraints) == len(TOPICS):
            break
    return recent, constraints


def task_context(state):
    return {"当前问题": state["question"], "任务": state.get("intent"),
            "当前商品": state.get("product"), "历史用户原话（仅供参考）": state.get("constraints", {})}


def evidence(rows, limit=12000):
    """Divide the text allowance across sources so no single document crowds out others."""
    output = []
    for index, row in enumerate(rows):
        text = row["text"]
        if row.get("url"):
            text = text.partition("\n原文：")[0].partition("\n")[2]
        item = {"title": row["title"], "text": text[:limit // (len(rows) - index)]}
        limit -= len(item["text"])
        if len(item["text"]) < len(text):
            item["截断"] = True
        if row.get("demo"):
            item["demo"] = True
        output.append(item)
    return output
