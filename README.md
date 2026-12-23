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
