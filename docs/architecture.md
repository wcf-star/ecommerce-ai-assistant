# 技术架构与设计决策

[返回项目首页](../README.md)　[接口契约](api-requirements.md)　[运行机制](runtime-optimizations.md)

## 组件与数据流

```mermaid
flowchart LR
  UI[Vue 工作台] -->|HTTP| API[FastAPI]
  UI <-->|WebSocket| G[LangGraph]
  API --> S[市场统计与资料生成]
  S --> DB[(MySQL)]
  API --> A[审核与发布]
  A --> DB
  DB --> W[后台索引同步]
  W --> V[(Chroma)]
  G --> T[白名单工具]
  T --> S
  T --> K[混合检索]
  DB --> K
  V --> K
  T --> R[固定官方协议页]
  G --> DB
  G --> L[模型网关]
  S --> L
  W --> L
```

业务状态以 MySQL 为准。Chroma 保存可重建的向量。图中的箭头表示调用或数据依赖，后台任务与 API 共享进程。实际入口见 [main.py](../backend/app/main.py) 和 [router.py](../backend/app/api/router.py)。

## 市场分析与报告

- 按品类读取竞品、标题与评价。价格分布描述样本供给，付款人数分布描述样本购买信号。商品之间的付款人数不能当作跨商品去重用户数。
- [定价算法](../backend/app/services/opportunity.py)只保留正价且付款人数为正的商品。以全体有效样本付款人数的第 75 百分位限制单款权重。至少三款成交样本才构成候选价格带，按截断后的权重和、付款人数中位数、较低最低价依次选择。胜出区间的原始付款份额不足 10% 时不推荐。区间内按限幅权重取价格中位数作为测试价。
- [查询](../backend/app/api/routes/market.py)使用同步路由承载同步 ORM 和计算。纯分析请求关闭持久化。需要留档时锁定品类，比较最新统计载荷，变化时写新版本。读取仍会计算，没有跨请求计算缓存。
- 策略报告按品类合并执行中的任务。非强制刷新时检查定价版本与商品更新时间。单独修改评价时应主动刷新。生成异常可返回统计模板，消费方应检查 fallback。商品定位在缺少指定报告时也可能同步生成报告。

## 资料版本与事务

| 对象 | 标识与一致性条件 |
| --- | --- |
| 商品草稿 | MaterialDraft 保存输入、输出、状态和依据。MaterialVersion 以草稿、版本唯一 |
| 审核任务 | ReviewTask.version 对应内容版本，revision 用于并发检查，approved_version 指向已批准版本 |
| 发布文档 | KnowledgeDocument 以任务、版本、分类唯一。ManualDocument 独立维护，接口使用 review- 和 manual- 前缀 |
| 对话 | Conversation 归属浏览器访问键摘要，ChatProduct 将会话绑定到审核任务和已发布版本 |
| 运行数据 | ReportJob、Attachment、GraphState 分别承载报告任务、策略关联和最新会话检查点 |

```mermaid
stateDiagram-v2
  draft --> pending_review: submit
  pending_review --> reviewing: start
  reviewing --> approved: approve
  reviewing --> rejected: reject
  rejected --> pending_review: 修改后 submit
  approved --> draft: revise
```

[审核接口](../backend/app/api/routes/review.py)按草稿、任务的顺序加行锁，校验 revision 后进入[状态机](../backend/app/services/workflow.py)。编辑内容创建新版本。新草稿不立即撤销旧版的已发布知识。审批通过时在同一数据库事务停用旧文档，插入非空的参数、功能、问答和说明。向量同步在提交后执行，存在短暂延迟。

## 问答与证据

1. [会话入口](../backend/app/api/routes/chat.py)检查归属、当前商品版本和是否等待人工。模型上下文取最近十条消息，每条最多 500 字。历史消息、检查点和临时图状态分别承担展示、恢复与当轮计算。
2. [状态图](../backend/app/agents/graph.py)先识别意图，再决定追问、转人工或调用工具。注册时读技能头部，执行时只加载命中的指令。同一批工具可并行，同品类共用一次只读分析。工具结果最多五条，图递归限制为 24 步。
3. [关键词检索](../backend/app/services/retrieval.py)采用字符对覆盖、标题加权和短语匹配。分块窗口 240 字符、步长 160。向量检索按允许文档 ID 过滤，再检查片段哈希。向量相似度低于 0.55 时跳过。融合分取原关键词分和加权分中的较大值，加权分为 0.55 × 关键词分 + 0.45 × 向量分。分数用于排序，不表示正确率。
4. 混合检索最多返回 20 条，问答知识工具去重后取前三条。运营指南单独走关键词匹配。官方检索只访问配置好的页面，按主题在本地匹配。无匹配时不能推出没有此项规定。
5. 流式片段用于草稿展示，回答校验失败可重写一次，再失败进入人工中断。最终消息和最新检查点同事务保存。恢复依赖同一会话和有效访问键。

## 故障与演进边界

保留 [运行手册](runtime-optimizations.md) 中的恢复策略。当前限制包括历史会话摘要未分页、单会话消息仍为 JSON、全文关键词扫描随库增长、报告取任务期间持有数据库连接。扩容前先测数据库连接等待、检索耗时和模型首段延迟，再评估消息拆表、检索索引与独立工作进程。
