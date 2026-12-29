from typing import Annotated, Literal

from fastapi import APIRouter, Form, HTTPException, UploadFile
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models.common import display_time
from app.models.knowledge import KnowledgeCategory, ManualDocument
from app.models.workflow import KnowledgeDocument
from app.services.knowledge_import import extract
from app.services.hybrid import search

router = APIRouter(prefix="/knowledge", tags=["knowledge"])
CategoryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=24)]


class Search(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class Category(BaseModel):
    name: CategoryName


class Edit(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    category: CategoryName
    status: Literal["active", "pending", "disabled"]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=15000)]


def documents(session, active_only=False):
    for model, prefix in ((KnowledgeDocument, "review"), (ManualDocument, "manual")):
        stmt = select(model).order_by(model.id.desc())
        if active_only:
            stmt = stmt.where(model.status == "active")
        for d in session.scalars(stmt):
            yield {"id": f"{prefix}-{d.id}", "title": d.title, "content": d.content,
                   "category": d.category, "source": d.source, "status": d.status,
                   "taskId": d.task_id, "version": d.version, "updatedBy": d.actor,
                   "updatedAt": display_time(d.updated_at)}


@router.get("")
def list_documents():
    with SessionLocal() as session:
        return sorted(documents(session), key=lambda d: d["updatedAt"], reverse=True)


@router.post("/search")
def search_knowledge(payload: Search):
    with SessionLocal() as session:
        rows = list(documents(session, active_only=True))
    items, mode = search(payload.query, rows)
    return {"query": payload.query, "items": items, "warning": None, "mode": mode}


@router.get("/categories")
def categories():
    with SessionLocal() as session:
        return list(session.scalars(select(KnowledgeCategory.name).order_by(KnowledgeCategory.id)))


@router.post("/categories", status_code=201)
def create_category(payload: Category):
    try:
        with SessionLocal.begin() as session:
            session.add(KnowledgeCategory(name=payload.name))
    except IntegrityError as exc:
        raise HTTPException(409, "分类已存在") from exc


@router.post("/imports", status_code=201)
def upload(files: list[UploadFile], category: Annotated[CategoryName, Form()]):
    if not 1 <= len(files) <= 10:
        raise HTTPException(422, "每次可导入 1 至 10 个文件")
    with SessionLocal.begin() as session:
        for file in files:
            title, content = extract(file)
            session.add(ManualDocument(title=title, category=category, content=content))
    return {"count": len(files)}


@router.patch("/documents/manual-{doc_id}")
def edit(doc_id: int, payload: Edit):
    with SessionLocal.begin() as session:
        doc = session.get(ManualDocument, doc_id)
        if not doc:
            raise HTTPException(404, "文档不存在")
        for key, value in payload.model_dump().items():
            setattr(doc, key, value)


@router.delete("/documents/manual-{doc_id}", status_code=204)
def delete(doc_id: int):
    with SessionLocal.begin() as session:
        doc = session.get(ManualDocument, doc_id)
        if not doc:
            raise HTTPException(404, "文档不存在")
        session.delete(doc)
