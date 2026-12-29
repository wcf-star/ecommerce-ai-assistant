# Ecommerce AI Assistant

面向电商运营与客服的闭环智能助手：竞品市场分析、上架资料包生成、人工审核、知识库同步和售前客服。

## 技术栈

- Frontend: Vue 3、Element Plus、ECharts、Pinia
- Backend: FastAPI、SQLAlchemy、WebSocket
- Agent: LangGraph
- Storage: MySQL、Chroma、文件存储
- Async: Celery、Redis
- Analysis: pandas、Pillow、OpenCV
- Export: openpyxl、python-docx

## 服务端口

| 服务 | 地址 |
|---|---|
| 前端 | http://localhost:5173 |
| 后端 API 文档 | http://localhost:8000/docs |
| Chroma | http://localhost:8001 |
| MySQL | localhost:3306 |
| Redis | localhost:6379 |

## 快速启动

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

首次启动后访问前端或通过 `http://localhost:8000/api/v1/health` 检查状态。

## 项目结构

```text
backend/app/
  api/routes/       FastAPI 路由
  core/             配置、日志、异常
  db/               数据库连接和迁移
  models/           SQLAlchemy 实体
  schemas/          Pydantic 输入输出模型
  services/         业务服务
  agents/           LangGraph Agent 与工具
  tasks/            Celery 异步任务
  main.py
frontend/src/
  api/              HTTP/WebSocket 客户端
  layouts/          主布局
  router/           页面路由
  stores/           Pinia 状态
  views/            页面
  components/       通用组件
docs/               架构和验收说明
storage/            上传文件与导出文件
```

## 智能问答开发运行

在 backend 目录安装 requirements.txt。已有知识库的环境运行
`python -m scripts.init_agent` 新增会话表及演示表。新环境运行
`python -m scripts.init_db` 后再启动 FastAPI。Vite 的 /api 代理需启用 WebSocket。

- 打开 /chat，选择「新建会话」进入 LangGraph。示例会话仍使用本地静态数据。
- 服务端读取 MODEL_GATEWAY_BASE_URL、MODEL_GATEWAY_API_KEY、MODEL_NAME 和 EMBEDDING_MODEL_NAME。网关须支持 OpenAI 兼容的工具调用和向量接口。本机已验证 qwen-plus 和 text-embedding-v3。
- 知识检索会把已生效的文档分块发送至配置的向量网关。问答会把问题、最近十条消息及命中的依据发送至配置的对话网关。部署前确认数据处理权限。
- 首次检索及文档变更后的检索会同步 Chroma 索引。向量服务异常时退回关键词。订单、库存和物流仅支持演示记录，示例订单 DEMO-20261225。
- 业务消息、反馈保存在 MySQL。浏览器仅保存会话访问密钥，清除站点数据后不能通过原密钥找回会话。旧版浏览器本地历史未自动上传。
- LangGraph 检查点保存在 backend/.agent-state/，请置于静态文件目录外。当前按单进程开发环境运行。人工接管由当前工作台操作者完成。多用户上线前需接入账户鉴权、客服角色权限及共享检查点。
- 回归测试使用 `python -m unittest discover -s tests -v`，不调用线上模型。
