# 开发与数据维护

[快速启动](../README.md)　[接口契约](api-requirements.md)　[验收](acceptance.md)

## 环境与初始化

根目录 .env 供 Compose 使用。直接在 backend 目录启动时，Settings 按当前工作目录读取 .env 或进程环境变量。两种启动方式的主机名不同，切勿直接复用容器内部地址。不要提交本地配置或访问键。

| 配置项 | 本机开发 | 容器网络 |
| --- | --- | --- |
| DATABASE_URL | mysql+pymysql 驱动，主机 127.0.0.1，端口 3306 | 主机 mysql，端口 3306 |
| CHROMA_HOST、CHROMA_PORT | 127.0.0.1、8001 | chromadb、8000 |
| APP_CORS_ORIGINS | 按本机前端来源配置，多个值以逗号分隔 | 仅允许实际工作台来源 |
| MODEL_GATEWAY_BASE_URL、MODEL_GATEWAY_API_KEY | 兼容 chat/completions 和 embeddings，密钥放在受控环境 | 按部署环境注入 |
| MODEL_NAME、EMBEDDING_MODEL_NAME | 已联调 qwen-plus、text-embedding-v3 | 确认工具调用、流式响应和向量维度可用 |

初始化前确认库名和备份。新库使用 scripts.init_db 创建实体、回填旧资料并写入演示记录。既有知识库单独补对话表可运行 scripts.init_agent。启动生命周期补建运行表。create_all 不负责变更已有列，升级存量结构前需另行审查迁移方案。

既有 MySQL 库升级长文档功能前，在 backend 目录执行 python -m scripts.expand_knowledge，将 knowledge_uploads.content 从 TEXT 扩为 MEDIUMTEXT。新库直接使用新字段类型。

## 竞品和运营文档

以下在 backend 目录执行，路径替换为实际输入。导入前先在隔离库验证一类商品。原始评价含个人信息时，先脱敏再进入开发库。

```powershell
.\.venv\Scripts\python.exe -m scripts.import_competitors --category "充电宝" --json "D:\samples\items.json" --images "D:\samples\images" --merge-reviews
.\.venv\Scripts\python.exe -m scripts.import_operations
```

JSON 顶层为数组。下列为合成样例，图片路径对应 images 目录。脚本按品类和来源商品 ID 匹配，文件内重复 ID 会跳过，标题或价格不合法的条目会被过滤。默认更新可能替换旧评价，需要保留时传 --merge-reviews，以用户、日期、规格和正文组合去重。

```json
[{"itemId":"sample-001","title":"便携充电宝示例商品","priceYuan":69,"salesCount":120,"mainImageLocal":"sample-001.jpg","reviews":[{"user":"样例用户","date":"2026-01-01","sku":"标准款","content":"出门携带方便，充电时略有发热。"}]}]
```

核对脚本输出的新增、更新、跳过、评价和图片数。用同一品类调用市场分析，检查样本量、价格及主图访问。运营文档脚本按分类和标题避免重复新增，已有同名正文不会被自动覆盖。直接脚本写库后等待下一次索引核对，关键词可先使用。

## 联调排障

| 现象 | 依次检查 |
| --- | --- |
| 页面能开但接口 404 | 打开 /openapi.json 确认实际端口与 /api/v1 前缀。Vite 默认代理 8000，自定义 DEV_BACKEND_PORT 需通过路由探测 |
| 问答无法连接 | 检查 WebSocket 握手、访问键、会话归属、网关模型。Vite 已启用 ws。当前 Nginx 样例缺少显式 Upgrade 和 /storage 代理，容器部署需补齐后联调 |
| 仅关键词命中 | 检查 Chroma、模型名称、向量网关、后台同步日志和文档生效状态。不要直接清空索引 |
| 报告停留 pending | 核对同品类 job、API 生命周期、数据库事务与网关超时。切勿循环新建强刷任务 |
| 商品版本已变更 | 保留旧会话用于追溯，在最新商品版本新建会话 |
| 其他浏览器看不到旧策略 | 先在原浏览器打开关联页触发迁移，检查报告是否仍存在。共享库不具备租户隔离 |

## 变更约定

改路由时同步前端适配器、接口文档和异常用例。改模型或检索策略时保留对照问题与引用，记录样本范围及版本。改表结构时写明存量回填和恢复办法。不要提交 .env、原始评价、聊天密钥、运行日志或向量数据。
