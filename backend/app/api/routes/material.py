from fastapi import APIRouter

router = APIRouter(prefix="/materials", tags=["materials"])


@router.post("/generate")
async def generate_material(payload: dict):
    product = payload.get("product", {})
    return {
        "title_candidates": [],
        "core_selling_points": [],
        "main_image_copy": [],
        "detail_outline": [],
        "parameter_table": product,
        "faq_drafts": [],
        "after_sales": {"content": "[待补充]", "sources": []},
        "message": "资料包生成骨架已就绪",
    }
