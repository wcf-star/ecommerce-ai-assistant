from fastapi import APIRouter, UploadFile, File, HTTPException

from typing import Literal
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models import MarketReport
from app.models.runtime import Attachment
from app.db.session import SessionLocal
from app.models import Category
from app.services.market import build_analysis, get_product_detail
from app.services.report import generate_report, request_report

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/analysis")
def get_market_analysis(category: str = "无线蓝牙耳机"):
    return build_analysis(category, persist=False)


@router.get("/products/{product_id}")
def get_market_product(product_id: int):
    product = get_product_detail(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="竞品商品不存在")
    return product


@router.get("/strategy/task")
def strategy_task(category: str, refresh: bool = False, job: str | None = None):
    if not job:
        with SessionLocal() as db:
            if not db.scalar(select(Category.id).where(Category.name == category)):
                raise HTTPException(404, "未找到该品类")
    return request_report(category, refresh, job)


@router.get("/strategy")
def get_market_strategy(category: str = "无线蓝牙耳机", refresh: bool = False):
    return generate_report(category, refresh)


@router.post("/imports")
async def import_competitor_data(
    excel_or_csv: UploadFile = File(...),
    comments_csv: UploadFile | None = File(default=None),
):
    if excel_or_csv.filename and not excel_or_csv.filename.lower().endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(status_code=422, detail="竞品数据仅支持 Excel 或 CSV")
    return {
        "task_id": "pending",
        "message": "导入接口已就绪，请接入异步解析任务",
        "file": excel_or_csv.filename,
    }


Page = Literal["materials", "review", "knowledge", "chat"]


@router.get("/attachments")
def attachments(page: Page):
    with SessionLocal() as db:
        rows = db.execute(select(Attachment, MarketReport, Category.name)
                          .join(MarketReport, Attachment.report_id == MarketReport.id)
                          .join(Category, Category.id == MarketReport.category_id)
                          .where(Attachment.page == page).order_by(Attachment.id.desc()))
        return [dict(id=a.id, targetPage=a.page, reportId=f"report-{r.id}", title=r.title,
                     category=name, markdown=r.markdown, createdAt=a.created_at) for a,r,name in rows]


@router.post("/attachments/{report_id}")
def attach(report_id: int, page: Page):
    try:
        with SessionLocal.begin() as db:
            if not db.get(MarketReport, report_id):
                raise HTTPException(404, "报告不存在")
            db.add(Attachment(report_id=report_id, page=page))
    except IntegrityError as exc:
        raise HTTPException(409, "该策略已添加到目标页面") from exc


@router.delete("/attachments/{link_id}", status_code=204)
def unlink(link_id: int):
    with SessionLocal.begin() as db:
        row = db.get(Attachment, link_id)
        if row:
            db.delete(row)
