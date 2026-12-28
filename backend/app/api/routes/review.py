from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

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
def reviews():
    with SessionLocal() as session:
        rows = session.execute(select(ReviewTask, MaterialDraft).join(MaterialDraft)
                               .order_by(ReviewTask.submitted_at.desc())).all()
        return [{
            "id": t.id, "draftId": d.id, "version": t.version, "revision": t.revision,
            "status": d.status, "category": d.input_payload.get("category"),
            "name": d.result_payload.get("title") or "（待补充标题）", "summary": d.position,
            "content": d.result_payload.get("detail"), "data": d.result_payload,
            "source": (d.basis or {}).get("model", "历史生成记录"),
            "createdAt": display_time(t.submitted_at), "submitter": t.submitter,
            "reviewer": t.reviewer, "reviewedAt": display_time(t.reviewed_at),
            "approvedVersion": t.approved_version, "reason": t.reason,
        } for t, d in rows]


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
