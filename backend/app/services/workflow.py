from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select, update

from app.models import MaterialDraft
from app.models.workflow import MaterialVersion, ReviewTask, ReviewLog, KnowledgeDocument

TextValue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Parameter(BaseModel):
    label: TextValue
    value: TextValue


class Question(BaseModel):
    question: TextValue
    answer: TextValue


class Content(BaseModel):
    title: TextValue
    position: TextValue = Field(max_length=256)
    concept: TextValue
    audience: TextValue
    priceRange: TextValue
    highlights: list[TextValue] = Field(min_length=1, max_length=10)
    sellingPoints: list[TextValue] = Field(min_length=1, max_length=10)
    detail: TextValue
    instructions: str = Field(default="", max_length=4000)
    parameters: list[Parameter] = Field(min_length=1, max_length=50)
    faq: list[Question] = Field(min_length=1, max_length=30)


def snapshot(session, draft, number, actor):
    session.add(MaterialVersion(draft_id=draft.id, number=number, actor=actor,
                                content=draft.result_payload))


def log(session, task, actor, action, reason=None):
    session.add(ReviewLog(task_id=task.id, version=task.version, actor=actor,
                          action=action, reason=reason))


def submit(session, draft, actor, historical=False):
    if draft.status != ("pending_review" if historical else "draft"):
        raise ValueError("当前状态不可提交，请刷新")
    task = session.scalar(select(ReviewTask).where(ReviewTask.draft_id == draft.id))
    if task:
        if historical:
            return
        transition(session, draft, task, "submit", actor)
        return
    draft.status = "pending_review"
    task = ReviewTask(draft_id=draft.id, version=1, submitter=actor,
                      submitted_at=draft.updated_at if historical else datetime.utcnow())
    session.add(task)
    session.flush()
    log(session, task, actor, "补录历史待审任务" if historical else "提交审核")


def backfill(session):
    for draft in session.scalars(select(MaterialDraft).with_for_update()):
        if not session.scalar(select(MaterialVersion.id).filter_by(draft_id=draft.id)):
            snapshot(session, draft, 1, "历史记录（未知）")
        if draft.status == "pending_review":
            submit(session, draft, "历史提交人未知", historical=True)


def publish(session, task, draft):
    if draft.status != "approved" or task.approved_version != task.version:
        raise ValueError("仅允许发布审核通过的最终版本")
    data = Content.model_validate(draft.result_payload)
    sections = {
        "商品参数": "\n".join(f"{p.label}：{p.value}" for p in data.parameters),
        "功能特点": "\n".join(data.sellingPoints),
        "常见问题": "\n\n".join(f"问：{q.question}\n答：{q.answer}" for q in data.faq),
        "使用说明": data.instructions.strip(),
    }
    session.execute(update(KnowledgeDocument).where(
        KnowledgeDocument.task_id == task.id).values(status="disabled"))
    for category, body in sections.items():
        if body:
            session.add(KnowledgeDocument(task_id=task.id, version=task.version,
                        category=category, title=f"{data.title} · {category}",
                        content=body, actor=task.reviewer))


def transition(session, draft, task, action, actor, content=None, reason=""):
    allowed = {
        "start": ("pending_review",),
        "edit": ("reviewing", "rejected", "draft"),
        "revise": ("approved",),
        "submit": ("draft", "rejected"),
        "approve": ("reviewing",),
        "reject": ("reviewing",),
    }
    if draft.status not in allowed.get(action, ()):
        raise ValueError("当前状态不允许该操作")
    if action in ("edit", "revise"):
        if not content:
            raise ValueError("缺少修改内容")
        if content.model_dump() == {"instructions": "", **draft.result_payload}:
            raise ValueError("资料未修改")
        draft.result_payload = content.model_dump()
        draft.position = content.position
        task.version += 1
        snapshot(session, draft, task.version, actor)
        if action == "revise":
            draft.status = "draft"
        label = "创建新版本" if action == "revise" else "编辑"
    elif action == "submit":
        if draft.status == "rejected" and session.scalar(select(ReviewLog.id).filter_by(
                task_id=task.id, version=task.version, action="驳回")):
            raise ValueError("请先修改驳回的资料")
        draft.status = "pending_review"
        task.submitter, task.submitted_at = actor, datetime.utcnow()
        task.reviewer = task.reviewed_at = task.reason = None
        label = "重新提交"
    elif action == "start":
        draft.status = "reviewing"
        label = "开始审核"
    else:
        if action == "reject" and not reason.strip():
            raise ValueError("请填写驳回原因")
        task.reviewer, task.reviewed_at = actor, datetime.utcnow()
        if action == "approve":
            if not draft.result_payload.get("title"):
                raise ValueError("请先编辑并补齐商品标题")
            draft.status = "approved"
            task.approved_version = task.version
            publish(session, task, draft)
            label = "通过并同步知识库"
        else:
            draft.status = "rejected"
            task.reason = reason.strip()
            label = "驳回"
    task.revision += 1
    log(session, task, actor, label, task.reason if action == "reject" else None)
