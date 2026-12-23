from fastapi import APIRouter

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/search")
async def search_knowledge(payload: dict):
    return {"query": payload.get("query", ""), "items": [], "warning": None}
