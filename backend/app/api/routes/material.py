from fastapi import Query, APIRouter, HTTPException, Body, UploadFile
from sqlalchemy import select, func
from sqlalchemy.orm import load_only

from app.db.session import SessionLocal
from app.models import MaterialDraft
from app.services.material import MaterialInput, generate_material, serialize_draft, serialize_history, submit_material

router = APIRouter(prefix="/materials", tags=["materials"])


@router.post("/generate")
def create_material(payload: MaterialInput):
    try:
        return generate_material(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/{draft_id}/submit")
def submit_for_review(draft_id: int, actor: str = Body(embed=True, max_length=64, pattern=r"\S")):
    try:
        return submit_material(draft_id, actor.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/history")
def get_material_history(page: int | None = Query(None, ge=1), status: str = "all"):
    d = MaterialDraft
    with SessionLocal() as db:
        stmt = select(d)
        if status != "all":
            stmt = stmt.where(d.status == status)
        rows = db.scalars(stmt.options(load_only(d.id, d.created_at, d.product, d.position, d.market,
                          d.audience, d.input_payload, d.status)).order_by(d.created_at.desc(), d.id.desc())
                          .limit(10).offset(((page or 1)-1)*10))
        items = [serialize_history(item) for item in rows]
        if page is None:
            return items
        return dict(items=items, total=db.scalar(stmt.with_only_columns(func.count()).select_from(d)))


@router.get("/{draft_id}")
def get_material_detail(draft_id: int):
    with SessionLocal() as session:
        draft = session.execute(
            select(MaterialDraft).where(MaterialDraft.id == draft_id)
        ).scalar_one_or_none()
        if draft is None:
            raise HTTPException(status_code=404, detail="商品资料草稿不存在")
        return serialize_draft(draft)


@router.post("/parse")
def parse_attachment(file: UploadFile):
    from io import BytesIO
    from zipfile import ZipFile
    from openpyxl import load_workbook

    raw = file.file.read(2_000_001)
    name = file.filename or ""
    if len(raw) > 2_000_000:
        raise HTTPException(422, "单个文件不能超过 2 MB")
    try:
        if name.lower().endswith(".xlsx"):
            with ZipFile(BytesIO(raw)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 12000000:
                    raise ValueError
            book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
            lines = []
            size = 0
            for sheet in book:
                if (sheet.max_row or 0) > 3000 or (sheet.max_column or 0) > 100:
                    raise ValueError
                for row in sheet.values:
                    line = "\\t".join(str(x) if x is not None else "" for x in row)
                    size += len(line) + 1
                    if size > 24000:
                        raise ValueError
                    lines.append(line)
            book.close()
            text = "\\n".join(lines)
        elif name.lower().endswith((".csv", ".txt")):
            text = raw.decode("utf-8-sig")
        else:
            raise ValueError
        if not text.strip() or len(text) > 24000:
            raise ValueError
    except Exception as exc:
        raise HTTPException(422, "请提供有效的 XLSX 或 UTF-8 CSV/TXT，最多 24000 字") from exc
    return {"name": name, "text": text}
