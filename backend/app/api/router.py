from fastapi import APIRouter

from app.api.routes import notifications, chat, health, knowledge, market, material, review

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(market.router)
api_router.include_router(material.router)
api_router.include_router(review.router)
api_router.include_router(knowledge.router)
api_router.include_router(chat.router)
api_router.include_router(notifications.router)
