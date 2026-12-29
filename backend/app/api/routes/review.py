from datetime import date, datetime, timedelta
from fastapi import Query, APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_

from app.db.session import SessionLocal
from app.models.common import display_time
from app.models import MaterialDraft
from app.models.workflow import ReviewTask, ReviewLog, MaterialVersion
from app.services.workflow import Content, transition

router = APIRouter(prefix="/reviews", tags=["reviews"])


class Operation(BaseModel):
    actor: str = Field(min_length=1, max_length=64, pattern=r"\S")
    revision: int
    action: str
    content: Content | None = None
    reason: str = Field(default="", max_length=300)


@router.get("")
def reviews(page: int | None = Query(None, ge=1), size: int = Query(10, ge=1, le=100),
            status: str = "all", category: str = "", q: str = "", focus: int | None = None,
            start: date | None = None, end: date | None = None):
    with SessionLocal() as session:
        d, t = MaterialDraft, ReviewTask
        base = select(t, d).join(d)
        cat = d.input_payload["category"].as_string()
        stmt = base
        if status != "all":
            stmt = stmt.where(d.status == status)
        if category and category != "全部分类":
            stmt = stmt.where(cat == category)
        if q.strip():
            stmt = stmt.where(or_(d.result_payload["title"].as_string().icontains(q.strip(), autoescape=True),
                                  d.position.icontains(q.strip(), autoescape=True)))
        if start:
            stmt = stmt.where(t.submitted_at >= datetime.combine(start, datetime.min.time())-timedelta(hours=8))
        if end:
            stmt = stmt.where(t.submitted_at < datetime.combine(end, datetime.min.time())+timedelta(hours=16))

        def view(t, d):
            return {
                "id": t.id, "draftId": d.id, "version": t.version, "revision": t.revision,
                "status": d.status, "category": d.input_payload.get("category"),
                "name": d.result_payload.get("title") or "（待补充标题）", "summary": d.position,
                "content": d.result_payload.get("detail"), "data": d.result_payload,
                "source": (d.basis or {}).get("model", "历史生成记录"),
                "createdAt": display_time(t.submitted_at), "submitter": t.submitter,
                "reviewer": t.reviewer, "reviewedAt": display_time(t.reviewed_at),
                "approvedVersion": t.approved_version, "reason": t.reason,
            }

        items = [view(*r) for r in session.execute(stmt.order_by(t.submitted_at.desc(), t.id.desc())
                                                  .limit(size).offset(((page or 1)-1)*size))]
        if page is None:
            return items
        selected = session.execute(base.where(t.id == focus)).first() if focus else None
        return dict(items=items, selected=view(*selected) if selected else None,
                    total=session.scalar(select(func.count()).select_from(stmt.with_only_columns(t.id).subquery())),
                    counts=dict(session.execute(select(d.status, func.count()).select_from(t).join(d)
                                                .group_by(d.status)).all()),
                    categories=session.scalars(select(cat).select_from(t).join(d).distinct()).all())


@router.get("/{task_id}")
def details(task_id: int):
    with SessionLocal() as session:
        task = session.get(ReviewTask, task_id)
        if not task:
            raise HTTPException(404, "审核任务不存在")
        draft = session.get(MaterialDraft, task.draft_id)
        logs = session.scalars(select(ReviewLog).filter_by(task_id=task_id).order_by(ReviewLog.id.desc()))
        versions = session.scalars(select(MaterialVersion).filter_by(
            draft_id=draft.id).order_by(MaterialVersion.number.desc()))
        return {"basis": draft.basis, "revision": task.revision,
                "events": [{"id": e.id, "time": display_time(e.created_at),
                            "content": f"{e.actor} · {e.action} · V{e.version} {e.reason or ''}"}
                           for e in logs],
                "versions": [{"version": v.number, "actor": v.actor, "data": v.content,
                              "time": display_time(v.created_at)} for v in versions]}


@router.post("/{task_id}/actions")
def decide(task_id: int, operation: Operation):
    with SessionLocal.begin() as session:
        draft_id = session.scalar(select(ReviewTask.draft_id).filter_by(id=task_id))
        if not draft_id:
            raise HTTPException(404, "审核任务不存在")
        draft = session.get(MaterialDraft, draft_id, with_for_update=True)
        task = session.get(ReviewTask, task_id, with_for_update=True)
        if task.revision != operation.revision:
            raise HTTPException(409, "任务已更新，请刷新后重试")
        try:
            transition(session, draft, task, operation.action, operation.actor.strip(),
                       operation.content, operation.reason)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return {"status": draft.status, "version": task.version}
