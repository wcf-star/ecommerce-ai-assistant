from fastapi import APIRouter

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.post("/decisions")
async def submit_review(payload: dict):
    return {
        "accepted": True,
        "action": payload.get("action"),
        "item_ids": payload.get("item_ids", []),
        "reason": payload.get("reason"),
    }
