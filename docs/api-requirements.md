# 接口契约与联调

[首页](../README.md)　[状态机与算法](architecture.md)　[早期需求存档](api-proposal-archive.md)

以下路径均相对 /api/v1。HTTP 参数类型、必填项及模型字段以运行服务的 [OpenAPI](http://127.0.0.1:8000/openapi.json) 和 [路由代码](../backend/app/api/routes) 为准。示例 ID 仅用于说明。错误一般从 detail 读取，校验错误可能是数组。

## 分页与兼容

审核、知识和资料历史传 page=1 起，响应含 items、total。审核与知识支持 size=1 至 100，默认 10。资料历史每页 10 条。未传 page 只返回首批数组，旧客户端不能用数组长度推断总量。筛选变化后重置到第一页。时间筛选以北京时间的自然日为边界。

## 市场与策略

| 方法与路径 | 调用约定 |
| --- | --- |
| GET /health | 进程状态，不检查依赖 |
| GET /market/analysis | category 指定品类，返回 total、priceRanges、products、strategy 等，查询不追加统计版本 |
| GET /market/products/{product_id} | 按竞品主键获取详情和评价，缺失返回 404 |
| GET /market/strategy/task | 首次传 category，可传 refresh=true。后续传同一 category 和 job |
| GET /market/strategy | 同步生成或复用报告，长耗时场景优先任务接口 |
| GET /market/attachments | page 是目标页面名，限定 materials、review、knowledge、chat |
| POST /market/attachments/{report_id} | 传数字报告 ID 与查询参数 page，重复关联返回 409 |
| DELETE /market/attachments/{link_id} | 使用关联 ID，成功 204，不删除原始报告 |
| POST /market/imports | 仅占位。实际导入使用[脚本](development.md) |

任务首次请求可能创建记录，禁止自动预取。pending 时保存 job 并间隔轮询，done 读取 report 和 fallback。busy 应退避，expired 先检查已有报告，failed 记录品类和任务号后再决定是否重试。避免在轮询时反复强制刷新。

## 商品定位与审核

| 方法与路径 | 调用约定 |
| --- | --- |
| POST /materials/parse | multipart 文件字段 file，单文件最多 2,000,000 字节 |
| POST /materials/generate | product、category、market、audience 必填。attachments 为 name/text 对象数组，最多五个、正文合计 24,000 字符 |
| GET /materials/history | page、status，返回历史摘要 |
| GET /materials/{draft_id} | 获取草稿详情与依据 |
| POST /materials/{draft_id}/submit | JSON 传 actor，使用草稿 ID |
| GET /reviews | page、size、status、category、q、start、end、focus。另返 counts、categories、selected |
| GET /reviews/{task_id} | 审核依据、历史版本与日志 |
| POST /reviews/{task_id}/actions | actor、revision、action，按操作附 content 或 reason |

指定策略时 strategyId 形如 report-42，同时传 strategyMarkdown，服务端检查品类和原报告正文。审核使用 task_id。start、edit、revise、submit、approve、reject 的前置状态见[架构](architecture.md)。编辑或修订需传完整 Content，字段定义见 [workflow.py](../backend/app/services/workflow.py)。收到 409 应重读详情并比较差异，不能直接覆盖。

```json
{"actor":"测试审核员","revision":3,"action":"reject","reason":"请区分单次续航与总续航"}
```

## 知识库

| 方法与路径 | 调用约定 |
| --- | --- |
| GET /knowledge | page、size、q、tab、status、source、categories。重复传 categories 表示多个分类。分页另返 stats、counts、recent |
| GET /knowledge/categories | 返回自建分类名称，前端合并内置分类 |
| GET /knowledge/documents/{origin}-{doc_id} | 按 manual 或 review 与数字 ID 读取生效全文，停用或不存在时返回 404 |
| DELETE /knowledge/categories | 查询参数 name。仅允许删除空的自建分类，成功 204，不存在 404，内置或含文档 409 |
| POST /knowledge/categories | JSON 传 name，长度 1 至 24。重名 409 |
| POST /knowledge/imports/check | multipart 字段 file，返回 title、length，不写库 |
| POST /knowledge/imports | multipart 字段 category 与重复的 files。每批 1 至 10 个文件，成功 201 |
| PATCH /knowledge/documents/manual-{doc_id} | 完整提交 title、category、content、status。状态 active、pending 或 disabled |
| DELETE /knowledge/documents/manual-{doc_id} | 仅手工文档，成功 204 |
| POST /knowledge/search | JSON 传 query，1 至 200 字符。返回 items、mode 等，仅查生效文档 |

商品目录使用 folders=true、status=active、task 和 version，返回匹配分类计数。打开目录时去掉 folders，保留范围参数并传 page。检索测试接口是全库测试，不能代替商品会话隔离测试。上传支持 DOCX、XLSX、TXT、CSV、MD。单文件最多 5 MiB，压缩内容展开后最多 20 MiB，正文最多 500,000 字符。

## 问答与通知

HTTP 请求携带 X-Chat-Key，值为当前浏览器生成的 64 位小写十六进制串。不要写入 URL、日志或示例数据仓库。

| 方法与路径 | 调用约定 |
| --- | --- |
| GET /chat/sessions | 会话摘要、商品选项、模型及工具。preview 最多 80 字符 |
| POST /chat/sessions | 可传查询参数 product_id，使用商品选项返回的审核任务 ID |
| GET /chat/sessions/{cid}/messages | 按归属加载单个会话消息、引用和执行记录 |
| POST /chat/sessions/{cid}/feedback | index 为消息下标，vote 为 up 或 down，可传 comment |
| GET /notifications | 审核动态与本浏览器待人工会话 |
| WS /chat/ws | 一次连接处理一轮请求，客户端在 15 秒内发首帧 |

首帧结构如下，替换 id、key 后发送。普通问题上限 200 字符。仅待人工会话可用 resume=true 提交人工回复，上限 2,000 字符。

```json
{"id":"<会话 UUID>","key":"<浏览器访问键>","text":"新品如何推广？","resume":false}
```

start、step 表示节点起止，多个工具可交错。token 是尚未校验的增量文本。重新进入生成节点时清空旧草稿。以 done.message 整体替换草稿，paused 表示等待人工。追问、转人工或非流式降级可能没有 token。error 后保留输入，断线先查询会话详情确认是否已保存，避免重复提交。
