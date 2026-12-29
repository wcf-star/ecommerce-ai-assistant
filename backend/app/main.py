from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.services.workers import lifespan
from app.api.router import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    lifespan=lifespan,
    title="Ecommerce AI Assistant",
    version="0.1.0",
    description="电商运营与智能客服闭环平台",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# 暴露本地存储目录（竞品主图等静态资源）
_storage_dir = Path(__file__).resolve().parents[2] / "storage"
if _storage_dir.exists():
    app.mount("/storage", StaticFiles(directory=str(_storage_dir)), name="storage")
