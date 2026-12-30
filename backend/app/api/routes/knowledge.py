from typing import Annotated, Literal

from fastapi import APIRouter, Query, Form, HTTPException, UploadFile
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select, func, literal, union_all, or_
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models.common import display_time
from app.models.knowledge import KnowledgeCategory, ManualDocument
from app.models.workflow import KnowledgeDocument
from app.services.knowledge_import import MAX_CHARS, extract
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
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_CHARS)]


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
def list_documents(page: int | None = Query(None, ge=1), size: int = Query(10, ge=1, le=100),
                   q: str = "", status: str = "", source: str = "", task: int | None = None,
                   version: int | None = None, categories: list[str] = Query(default=[]),
                   tab: str = "", folders: bool = False):
    k, m = KnowledgeDocument, ManualDocument
    docs = union_all(
        select(k.id, literal("review").label("origin"), k.title, k.content, k.category, k.source,
               k.status, k.task_id, k.version, k.actor, k.updated_at),
        select(m.id, literal("manual"), m.title, m.content, m.category, literal(m.source),
               m.status, literal(None), literal(None), literal(m.actor), m.updated_at)
    ).subquery()
    c = docs.c
    stmt = select(docs)
    if q.strip():
        stmt = stmt.where(or_(*(field.icontains(q.strip(), autoescape=True)
                               for field in (c.title, c.content, c.category, c.source))))
    if task is not None:
        stmt = stmt.where(c.task_id == task, c.version == version)
    if status and status != "all":
        stmt = stmt.where(c.status == status)
    if source and source != "全部来源":
        stmt = stmt.where(c.source == source)
    groups = {"商品知识": ["商品知识", "商品参数", "功能特点", "使用说明"], "常见问题": ["常见问题"],
              "业务规则": ["售后服务", "物流配送", "配送时效", "运费说明"], "政策文档": ["退换货政策", "保修服务"]}
    if tab in groups:
        stmt = stmt.where(c.category.in_(groups[tab]))
    if categories:
        stmt = stmt.where(c.category.in_(categories))
    order = (c.updated_at.desc(), c.origin, c.id.desc())
    with SessionLocal() as db:
        if folders:
            return {"counts": dict(db.execute(stmt.with_only_columns(c.category, func.count())
                                               .group_by(c.category)).all())}
        rows = db.execute(stmt.order_by(*order).limit(size).offset(((page or 1)-1)*size))
        items = [dict(id=f"{d.origin}-{d.id}", title=d.title, content=d.content, category=d.category,
                      source=d.source, status=d.status, taskId=d.task_id, version=d.version,
                      updatedBy=d.actor, updatedAt=display_time(d.updated_at)) for d in rows]
        if page is None:
            return items
        total = db.scalar(stmt.with_only_columns(func.count()).select_from(docs))
        counts, stats = {}, {"total": 0, "pending": 0, "active": 0}
        for category, state, n in db.execute(select(c.category, c.status, func.count()).group_by(c.category,c.status)):
            counts[category] = counts.get(category, 0) + n
            stats[state] = stats.get(state, 0) + n
            stats["total"] += n
        recent = [dict(id=f"{d.origin}-{d.id}", title=d.title, updatedAt=display_time(d.updated_at))
                  for d in db.execute(select(c.origin,c.id,c.title,c.updated_at).order_by(*order).limit(2))]
        return dict(items=items, total=total, stats=stats, counts=counts, recent=recent)


@router.get("/documents/{origin}-{doc_id}")
def read_document(origin: Literal["manual", "review"], doc_id: int):
    with SessionLocal() as db:
        row = db.get(ManualDocument if origin == "manual" else KnowledgeDocument, doc_id)
        if not row or row.status != "active":
            raise HTTPException(404, "文档已停用或不存在")
        return {"title": row.title, "content": row.content}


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


BUILTIN = {"商品知识", "商品参数", "使用说明", "功能特点", "售后服务", "退换货政策",
           "保修服务", "物流配送", "配送时效", "运费说明", "常见问题", "其他问题"}


@router.delete("/categories", status_code=204)
def delete_category(name: CategoryName):
    if name in BUILTIN:
        raise HTTPException(409, "内置分类不能删除")
    with SessionLocal.begin() as session:
        row = session.scalar(select(KnowledgeCategory).filter_by(name=name).with_for_update())
        if not row:
            raise HTTPException(404, "分类不存在")
        for model in (ManualDocument, KnowledgeDocument):
            if session.scalar(select(model.id).filter_by(category=row.name).limit(1)):
                raise HTTPException(409, "分类下仍有文档，请先移至其他分类")
        session.delete(row)


@router.post("/categories", status_code=201)
def create_category(payload: Category):
    if payload.name in BUILTIN:
        raise HTTPException(409, "分类已存在")
    try:
        with SessionLocal.begin() as session:
            session.add(KnowledgeCategory(name=payload.name))
    except IntegrityError as exc:
        raise HTTPException(409, "分类已存在") from exc


@router.post("/imports/check")
def check_file(file: UploadFile):
    title, body = extract(file)
    return {"title": title, "length": len(body)}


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
