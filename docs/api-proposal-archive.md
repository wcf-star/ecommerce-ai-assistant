# 早期接口需求存档

> 本文记录原始目标，示例路径和字段部分已废弃。联调以[现行接口](api-requirements.md)为准。

## 2. 通用约定

- **Base URL：** `/api/v1`；前端 Axios client 已配置此前缀。
- **JSON 命名：** 请求和响应统一使用 `snake_case`；前端在 API 层映射为当前视图使用的 `camelCase`。
- **时间：** 服务端传 ISO 8601 时间，建议带时区，例如 `2026-12-26T12:30:00Z`；前端负责本地化显示。
- **分页：** 列表接口使用 `page`（从 1 开始）、`page_size`，返回 `{ "items": [], "total": 0, "page": 1, "page_size": 20 }`。页面当前默认每页 10 条。
- **成功响应：** 资源查询直接返回 JSON；异步任务提交返回 `202 Accepted` 和 `task_id`。
- **错误响应：** 建议统一为 `{ "error": { "code": "VALIDATION_ERROR", "message": "可读错误信息", "details": [] }, "request_id": "..." }`。现有 FastAPI 默认 `detail` 错误需要在接入层统一或由前端 adapter 兼容。
- **状态码：** `400/422` 参数校验失败，`401/403` 未认证/无权限，`404` 资源不存在，`409` 状态冲突，`413` 上传超限，`5xx` 服务端错误。
- **文件上传：** 使用 `multipart/form-data`；校验文件类型、文件大小和内容安全。接口返回稳定的 `file_id`，后续业务请求传 ID，不依赖客户端文件名。

## 3. 市场分析

### 3.1 获取分析结果

`GET /market/analysis`

| 参数 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `category` | string | 是 | 商品品类，例如“无线蓝牙耳机” |
| `import_id` | string | 否 | 指定某次导入数据；未提供时使用该品类最近一次有效数据 |

响应至少应包含页面分析卡片和商品列表所需数据：

```json
{
  "category": "无线蓝牙耳机",
  "total": 48,
  "updated_at": "2026-12-26T12:35:00Z",
  "price_ranges": [
    { "label": "0-500", "value": 12, "unit": "percent" }
  ],
  "buyer_segments": [
    { "label": "Top 20%（≥1万）", "value": 52, "unit": "percent", "color": "#2879ed" }
  ],
  "findings": ["价格集中在 1,000–1,500 元区间。"],
  "keywords": [{ "label": "降噪", "count": 32 }],
  "highlights": ["主动降噪", "长续航"],
  "review_terms": [
    { "label": "音质", "size": "large", "color": "blue" }
  ],
  "risks": [{ "label": "续航不足", "value": 28, "unit": "percent" }],
  "risk_reasons": ["续航短"],
  "products": [
    {
      "id": "product-001",
      "name": "无线蓝牙降噪耳机",
      "price": 199.0,
      "currency": "CNY",
      "buyer_count": 12800,
      "category": "耳机",
      "highlights": "主动降噪、长续航",
      "image_url": "https://..."
    }
  ]
}
```

价格和付款人数应返回数值，由前端格式化显示；不要返回 `"1,399.00"`、`"12.8 万"` 这类仅适合展示的字符串作为计算字段。`price_ranges.value`、占比等指标需定义为百分比，并保证分桶、总量及精度规则一致。词云 `size` 可取 `small | medium | large | hero`，颜色使用前端支持的枚举或主题 token。

页面“分析结果/原始数据”切换当前复用同一批商品数据。若商品量较大，建议另提供：

- `GET /market/products?category=...&import_id=...&page=1&page_size=10`：竞品列表分页和筛选。
- `GET /market/products/{product_id}`：商品详情。
- `GET /market/products/{product_id}/reviews?page=1&page_size=20`：评价详情。当前两个行操作只是提示占位，启用前需补充详情 UI。

### 3.2 获取完整 Markdown 策略报告

`GET /market/strategy`

| 参数 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `category` | string | 是 | 当前分析的商品品类 |
| `import_id` | string | 否 | 指定分析数据批次 |

建议返回 JSON 字符串字段，Markdown 原文可包含较长报告、表格、标题、列表及引用：

```json
{
  "id": "strategy-123",
  "category": "无线蓝牙耳机",
  "title": "无线蓝牙耳机市场机会与产品策略报告",
  "markdown": "# 市场机会与产品策略报告\n\n## 一、市场机会判断\n...",
  "created_at": "2026-12-27T05:30:00Z"
}
```

前端负责 Markdown 解析、HTML 净化和样式渲染；服务端返回 Markdown，不应返回可直接执行的 HTML。报告弹层支持下载 PDF、Word（当前 Word 导出为 `.doc`）以及将报告添加到目标页面。Markdown 报告应避免依赖外部图片或脚本；若包含链接，前端按安全策略净化。

### 3.3 添加策略到目标页面

`POST /market/strategies/{strategy_id}/attachments`

```json
{
  "target_page": "knowledge"
}
```

`target_page` 枚举：`materials | review | knowledge | chat`。成功时返回关联记录 ID、目标页面和策略标题；相同策略重复添加到同一页面应返回 `409` 或幂等返回已有记录。前端会在目标页面显示可打开和移除的策略引用。建议补充：

- `GET /market/strategy-attachments?target_page=knowledge`：查询某目标页面已添加的策略。
- `DELETE /market/strategy-attachments/{attachment_id}`：从目标页面移除策略引用，不删除原策略报告。

目前前端使用 `localStorage` mock 保存关联记录；接入服务端后由 API adapter 替换本地读写。

### 3.4 导入竞品数据

`POST /market/imports`（已有后端骨架）

`multipart/form-data` 字段：

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `excel_or_csv` | file | 是 | 竞品商品数据，支持 `.xlsx`、`.xls`、`.csv` |
| `comments_csv` | file | 否 | 可选评价数据 CSV |

建议返回 `202`：`{ "task_id": "...", "status": "queued", "message": "导入任务已创建" }`。增加 `GET /market/imports/{task_id}` 查询解析、校验、分析状态及失败明细；成功后提供 `import_id`，供分析页读取。导入校验应返回行号、字段名和原因，并处理商品 ID 去重。页面尚未提供市场分析文件上传控件，启用导入接口前需明确由哪个页面发起上传。

## 4. 商品定位与上架资料生成

### 4.1 上传竞品附件

`POST /materials/attachments`，接收一份或多份竞品资料附件，支持页面当前声明的 `.xlsx`、`.xls`、`.csv`、`.pdf`、`.png`、`.jpg`、`.jpeg`、`.webp`。返回文件 ID、文件名和处理状态。当前页面只在浏览器暂存文件并将文件名放入 mock 请求；正式接口接入前需要改为先上传，再提交 `attachment_ids`。

### 4.2 生成资料包

`POST /materials/generate`（已有后端骨架，当前仅为占位实现）

建议请求：

```json
{
  "product": {
    "name": "无线蓝牙耳机",
    "parameters_text": "支持降噪，续航 30 小时，Type-C 充电"
  },
  "market": "domestic",
  "audience": "young_adults_18_35",
  "attachment_ids": ["file-123"]
}
```

`parameters_text` 对应页面的产品参数文本框（最多 500 字符）。市场枚举为 `domestic | overseas | other`；目标人群建议使用稳定编码，前端负责显示中文名称。若暂时沿用页面当前值，也可传中文字符串，但需前后端固定同一组枚举值。生成成功响应应适配页面实际使用的结构：

```json
{
  "id": "material-123",
  "position": "高性价比的智能降噪蓝牙耳机",
  "concept": "面向年轻消费群体的音频体验定位。",
  "audience": "18-35岁年轻人、学生及上班族",
  "price_range": { "min": 129, "max": 199, "currency": "CNY" },
  "highlights": ["主动降噪", "超长续航", "舒适佩戴"],
  "title": "无线蓝牙降噪耳机 长续航 舒适佩戴",
  "selling_points": ["主动降噪，沉浸式音质体验"],
  "detail": "商品详情文案……",
  "parameters": [{ "label": "连接方式", "value": "Bluetooth 5.3" }],
  "faq": [{ "question": "耳机支持主动降噪吗？", "answer": "支持。" }],
  "created_at": "2026-12-26T12:30:00Z"
}
```

当前后端骨架使用 `title_candidates`、`core_selling_points` 等字段，与页面 mock 的 `title`、`selling_points` 等不同，需通过 Pydantic schema 统一，不要让页面直接依赖两套格式。生成可能较耗时：可先同步返回完整结果；若改为异步任务，则返回 `202 + task_id`，提供 `GET /materials/tasks/{task_id}` 查询进度，前端需补充轮询/等待状态。

### 4.3 历史记录

- `GET /materials/history?page=1&page_size=10`：返回 `id`、`created_at`、产品摘要和核心定位。
- `GET /materials/history/{material_id}`：返回对应完整生成内容；当前 mock 的查看接口不按历史 ID 读取，正式接入必须按 ID 返回。
- 重新生成复用 `POST /materials/generate`，历史记录需要保存新生成版本。

目前页面没有“提交审核”按钮。若产品流程要求生成后进入审核队列，需先补充明确的用户操作，再提供 `POST /reviews` 或 `POST /materials/{id}/submit-review`；不要在生成接口内隐式提交审核。

## 5. 审核中心

### 5.1 查询审核列表

`GET /reviews`

查询参数：`status`（`pending | approved | rejected | all`）、`category`、`created_from`、`created_to`、`keyword`、`page`、`page_size`。关键词匹配商品名和摘要。响应包含分页数据及状态计数：

```json
{
  "items": [
    {
      "id": "RV-20251222-1430",
      "name": "便携式榨汁杯",
      "summary": "小巧便携，随时享受新鲜果汁。",
      "category": "家用电器",
      "created_at": "2025-12-22T06:30:00Z",
      "status": "pending",
      "source": "ai_generated",
      "content": "完整商品资料……"
    }
  ],
  "total": 3,
  "page": 1,
  "page_size": 10,
  "counts": { "pending": 3, "approved": 0, "rejected": 0 }
}
```

- `GET /reviews/{review_id}`：读取完整审核项及关联的商品定位、竞品报告、知识库依据。
- `GET /reviews/{review_id}/events`：读取此条审核记录的操作时间线；当前 mock 是全局事件列表，接入时应按审核项隔离。
- `PATCH /reviews/{review_id}`：编辑 `name`、`summary`、`content`。仅允许未终结的审核项编辑，或由业务规则另行定义。

### 5.2 审核决定

已有骨架 `POST /reviews/decisions` 支持 `action`、`item_ids`、`reason`，建议统一请求校验：

```json
{
  "action": "approve",
  "item_ids": ["RV-20251222-1430"],
  "reason": null
}
```

`action` 为 `approve | reject`；驳回时 `reason` 必填且最多 300 字。成功响应返回每个 ID 的最终状态及失败项，避免批量场景出现整体成功但部分未处理。另可提供单项快捷接口 `POST /reviews/{review_id}/decision`，但不应同时维护两套不同规则。

审核通过需记录操作者、时间和内容版本，并按架构约定将通过版本同步到知识库；重复提交相同决定应以 `409` 或幂等成功明确处理。审核统计、列表状态和操作记录须在决定成功后保持一致。

## 6. 知识库

页面中的文档列表、分类树、筛选、统计和最近更新目前均由一次 mock 数据加载后在前端处理。接入后建议采用分页查询，避免将全库数据一次性传给浏览器。

### 6.1 分类、列表和统计

- `GET /knowledge` 或 `GET /knowledge/documents`：建议最终统一使用 `GET /knowledge/documents`。参数包括 `tab`（`product | faq | business | policy | all`）、`category_id`、`status`（`active | pending | disabled`）、`source`（`ai_generated | manual_upload`）、`keyword`、`page`、`page_size`。
- `GET /knowledge/categories`：返回树形分类及文档数量。
- `GET /knowledge/stats`：返回 `total`、`active`、`pending`。
- `GET /knowledge/documents/recent?limit=3`：返回最近更新列表；也可以合并进列表页响应。

列表项字段：`id`、`title`、`category_id`、`category_name`、`source`、`status`、`updated_by`、`updated_at`。文档详情接口需额外返回 `content`、解析状态及可展示的源文件信息；当前详情弹窗只有元信息，正文是静态说明，展示真实正文时需同步改前端。

### 6.2 文档、分类管理及导入

- `GET /knowledge/documents/{document_id}`：读取文档详情。
- `PATCH /knowledge/documents/{document_id}`：更新 `title`、`category_id`、`status`；服务端维护 `updated_by`、`updated_at`。
- `DELETE /knowledge/documents/{document_id}`：删除/停用文档及其索引，需按权限和业务规则确认是否软删除。
- `POST /knowledge/categories`：创建分类，必填名称和可选 `parent_id`；名称重复返回 `409`。当前新增分类只修改前端本地状态，未写入 mock API。
- `POST /knowledge/imports`：批量上传 Word、PDF、TXT、Markdown、Excel/CSV 文件，接收 `files[]` 和可选 `category_id`。返回任务 ID；增加 `GET /knowledge/imports/{task_id}` 获取解析结果、每个文件的状态和错误原因。
- 现有 `POST /knowledge/search` 是知识检索接口，不等同于页面文档列表；应继续用于客服检索或内部召回，不建议复用作管理列表查询。

当前批量导入实现只是按文件名创建文档，页面的多选框也尚未触发批量操作接口。后续若需要批量删除、批量启停等功能，再增加对应批量接口和页面操作，不属于当前已实现交互。

## 7. 任务状态与联调验收

对文件解析、知识入库等异步任务，建议共用状态模型：`queued | processing | succeeded | failed`，响应提供 `task_id`、`progress`、`created_at`、`updated_at`、错误详情。任务终态后，列表、计数、最近更新和搜索索引应反映最终结果。

联调至少验证：

1. 市场分析按品类返回图表所需统计和可分页商品，空数据、导入失败有明确状态。
2. 定位生成接受表单和已上传附件 ID，返回预览所需的全部字段；历史查看按 ID 返回对应版本。
3. 审核筛选、分页、编辑、通过和驳回生效；驳回无原因不能成功，通过后知识库同步和时间线可见。
4. 知识库分类、筛选、分页、编辑、删除、导入及统计一致；导入失败可定位到具体文件。
5. 所有接口对无效 ID、非法状态、越权和重复操作返回约定错误，不以空列表或成功响应掩盖失败。
