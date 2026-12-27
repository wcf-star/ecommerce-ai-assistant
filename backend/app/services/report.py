"""LLM 分析报告：把结构化统计作为上下文交给模型，输出带证据的 Markdown。"""

import json
from datetime import datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Category, MarketReport
from app.services.llm import LLMError, chat
from app.services.market import build_analysis


def build_context(analysis: dict, category_name: str) -> dict:
    """提炼出交给模型的紧凑结构化上下文。"""
    stats = analysis.get("stats") or {}
    nlp = analysis.get("nlp") or {}
    strategy = analysis.get("strategy") or {}
    return {
        "品类": category_name,
        "样本量": analysis.get("total"),
        "价格统计": {
            "中位数": stats.get("priceMedian"),
            "均值": stats.get("priceMean"),
            "最低": stats.get("priceMin"),
            "最高": stats.get("priceMax"),
            "区间分布": stats.get("priceRanges"),
        },
        "付款人数分布": stats.get("buyerSegments"),
        "高频卖点": analysis.get("highlights"),
        "评价情感分布": nlp.get("sentiment"),
        "用户需求(按负面提及)": nlp.get("needs"),
        "差评风险": nlp.get("risks"),
        "产品形态对比": strategy.get("productForms"),
        "机会点": {
            "标题": strategy.get("opportunityTitle"),
            "推荐价位": strategy.get("recommendedPriceRange"),
            "理由": strategy.get("opportunityReasons"),
        },
    }


def build_prompt(context: dict) -> str:
    return (
        "你是一名严谨的电商市场分析师。请基于下面的结构化统计数据，生成一份市场分析报告（Markdown）。\n"
        "必须包含这些章节：## 一、市场现状 / ## 二、消费者需求 / ## 三、竞品优势与不足 / "
        "## 四、市场机会 / ## 五、产品定位建议 / ## 六、风险提示。\n"
        "硬性要求：\n"
        "1. 每个结论都必须引用下方数据中的具体数字作为证据（例如「60-100 元区间占比 33%」）。\n"
        "2. 凡是无法从数据中得出的结论，必须明确标注为「推测」或「待验证」。\n"
        "3. 不得编造数据；数据里没有的，不要臆造具体百分比。\n\n"
        "结构化数据：\n"
        + json.dumps(context, ensure_ascii=False, indent=2)
    )


def build_template_report(analysis: dict, category_name: str) -> str:
    """模型不可用时的模板回退（同样带数据证据）。"""
    stats = analysis.get("stats") or {}
    nlp = analysis.get("nlp") or {}
    strategy = analysis.get("strategy") or {}
    price_ranges = "、".join(f"{b['label']}元({b['value']}%)" for b in (stats.get("priceRanges") or []))
    needs = "、".join(f"{n['label']}(负面{n['negative']})" for n in (nlp.get("needs") or [])[:5])
    forms = "；".join(f"{f['form']}({f['count']}款,中位{f['medianPrice']}元)" for f in (strategy.get("productForms") or [])[:5])
    risks = "、".join(f"{r['label']}({r['value']}%)" for r in (nlp.get("risks") or [])[:3])
    return f"""# {category_name} 市场机会与产品策略报告

> 品类：{category_name}
> 报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}

## 一、市场现状

- 本次共分析竞品 **{analysis.get('total', 0)}** 款。
- 价格区间分布：{price_ranges or '暂无'}。
- 价格中位数 **{stats.get('priceMedian')} 元**，均值 **{stats.get('priceMean')} 元**（价格区间 {stats.get('priceMin')}–{stats.get('priceMax')} 元）。

## 二、消费者需求

- 评价中关注度较高的需求点：{needs or '暂无'}。
- 评价情感分布：{nlp.get('sentiment') or '暂无'}。

## 三、竞品优势与不足

- 高频卖点：{"、".join(analysis.get('highlights') or []) or '暂无'}。
- 产品形态对比：{forms or '暂无'}。
- 差评风险：{risks or '暂无'}。

## 四、市场机会

- **{strategy.get('opportunityTitle') or '待定'}**（{strategy.get('priority') or '待定'}）
- {strategy.get('opportunitySummary') or ''}
- 依据：{"；".join(strategy.get('opportunityReasons') or []) or '暂无'}。

## 五、产品定位建议

- 建议测试价位：**{strategy.get('recommendedPriceRange') or '待定'}**
- 建议产品形态：**{strategy.get('productForm') or '待定'}**
- 核心卖点：**{strategy.get('coreSellingPoints') or '待定'}**

## 六、风险提示

- 上述需求与机会判断基于当前 {analysis.get('total', 0)} 款样本，扩大样本后结论可能变化（待验证）。
- 对续航、连接稳定性等参数建议以实测数据为准，避免绝对化承诺。
- 本报告为模板回退版本，未经过模型推理深加工。
"""


def generate_report(category_name: str, refresh: bool = False) -> dict:
    # 优先返回最近一次已存储的报告（便于追溯与复用）；refresh=True 时重新生成
    with SessionLocal() as session:
        category = session.execute(select(Category).where(Category.name == category_name)).scalar_one_or_none()
        if category is not None and not refresh:
            latest = session.execute(
                select(MarketReport)
                .where(MarketReport.category_id == category.id)
                .order_by(MarketReport.id.desc())
            ).scalars().first()
            if latest is not None:
                return {
                    "id": f"report-{latest.id}",
                    "category": category_name,
                    "title": latest.title,
                    "markdown": latest.markdown,
                    "createdAt": latest.created_at.strftime("%Y-%m-%d %H:%M:%S") if latest.created_at else None,
                }

    analysis = build_analysis(category_name)
    context = build_context(analysis, category_name)

    model_name = None
    try:
        markdown = chat([
            {"role": "system", "content": "你是严谨的电商市场分析师，只基于给定数据作答。"},
            {"role": "user", "content": build_prompt(context)},
        ], max_tokens=2500, temperature=0.3)
        model_name = "qwen-plus"
    except LLMError:
        markdown = build_template_report(analysis, category_name)
        model_name = "template-fallback"

    title = f"{category_name}市场机会与产品策略报告"

    with SessionLocal() as session:
        category = session.execute(select(Category).where(Category.name == category_name)).scalar_one_or_none()
        report = MarketReport(
            category_id=category.id if category else None,
            model_name=model_name,
            title=title,
            markdown=markdown,
            evidence=context,
            status="generated",
        )
        session.add(report)
        session.commit()
        report_id = report.id

    return {
        "id": f"report-{report_id}",
        "category": category_name,
        "title": title,
        "markdown": markdown,
        "createdAt": datetime.now().isoformat(),
    }
