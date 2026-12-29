# Ecommerce AI Assistant

面向电商运营人员的工作台。用竞品和评价数据生成市场策略，结合自有商品参数生成上架资料。运营人员审核通过后，系统按版本发布知识，智能问答可引用已生效资料。

## 文档导航

| 任务 | 文档 |
| --- | --- |
| 理解模块、数据关系、算法和故障边界 | [技术架构](docs/architecture.md) |
| 联调 HTTP、WebSocket 和分页 | [接口说明](docs/api-requirements.md) |
| 初始化环境、导入样本、排查故障 | [开发与数据维护](docs/development.md) |
| 运维报告任务、检查点、索引和缓存 | [运行机制](docs/runtime-optimizations.md) |
| 复现测试、验证交付结果 | [验收清单](docs/acceptance.md) |

## 本地启动

推荐使用 MySQL 8、Chroma、Python 3.10 和支持 Vite 6 的 Node.js 22。本地开发用 Vite 代理 HTTP、WebSocket 和主图。以下命令在仓库根目录的 PowerShell 中执行。

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d mysql chromadb
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

先按[配置说明](docs/development.md)准备 backend/.env，确认连接的是目标开发库。MySQL 就绪后在 backend 目录运行：

```powershell
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

另开终端，从仓库根目录启动前端：

```powershell
Set-Location frontend
npm ci
npm run dev
```

打开 [市场分析](http://localhost:5173/market)、[接口文档](http://127.0.0.1:8000/docs) 或 [健康检查](http://127.0.0.1:8000/api/v1/health)。健康检查仅表示 API 进程可访问。新库需要另行导入竞品和运营文档。

## 项目结构

| 路径 | 责任 |
| --- | --- |
| backend/app/api/routes | 参数、事务入口、会话归属检查和事件传输 |
| backend/app/services | 定价、报告、资料生成、审核、检索、后台同步 |
| backend/app/agents | LangGraph 状态图、技能注册、工具白名单和检查点 |
| backend/app/models | SQLAlchemy 实体及唯一约束 |
| backend/scripts、backend/tests | 初始化、数据导入和回归测试 |
| frontend/src | Vue 3 页面、Element Plus 组件、路由、API 适配与缓存 |
| frontend/tests | Playwright 浏览器回归 |
| storage/images | 竞品主图。storage 通过静态路由公开，禁止存放密钥和私有附件 |

## 部署边界

当前适用于可信的共享工作区。没有账号登录和角色授权。浏览器访问键只隔离问答会话，审核、策略关联和知识库由工作区共享。订单、库存、物流为演示数据。平台规则仅检索已配置的三个官方协议页面。

模型网关可能处理商品参数、竞品摘要、运营资料、问题、历史消息和召回片段。启动索引同步前确认处理权限。Redis 和 Celery 有部署配置，现行报告任务由 MySQL 队列和进程内工作线程执行。不要把容器清单当成完整的生产部署验收。
