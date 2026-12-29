from fastapi import APIRouter
from sqlalchemy import select

from app.api.routes.chat import Owner, owner_id
from app.db.session import SessionLocal
from app.models.chat import Conversation
from app.models.common import display_time
from app.models.material import MaterialDraft
from app.models.workflow import ReviewTask

router = APIRouter(tags=["notifications"])
LABELS = {"pending_review": "待审核", "reviewing": "审核中",
          "approved": "已通过并同步知识库", "rejected": "已驳回"}


@router.get("/notifications")
def notifications(key: Owner):
    with SessionLocal() as db:
        tasks = db.execute(select(ReviewTask, MaterialDraft.status,
                                  MaterialDraft.result_payload["title"].as_string())
                           .join(MaterialDraft, ReviewTask.draft_id == MaterialDraft.id)
                           .where(MaterialDraft.status.in_(LABELS)))
        items = [{
            "id": f"review-{task.id}-{task.revision}", "target": "review", "record": task.id,
            "title": title or f"商品资料 #{task.id}", "label": LABELS[status],
            "actionable": status != "approved", "time": display_time(task.updated_at),
            "detail": f"V{task.version} · " + (task.reason if status == "rejected" and task.reason
                                              else f"{task.submitter} 提交"),
        } for task, status, title in tasks]
        pending = db.execute(select(Conversation.id, Conversation.updated_at).where(
            Conversation.owner == owner_id(key), Conversation.pending.is_(True)))
        for cid, updated in pending:
            items.append({"id": f"chat-{cid}-{updated.isoformat()}", "target": "chat",
                          "record": cid, "label": "待人工回复", "actionable": True,
                          "title": f"智能问答 · 会话 {cid[:8]}", "detail": "智能体已暂停，等待人工接管",
                          "time": display_time(updated)})
    return sorted(items, key=lambda row: row["time"], reverse=True)
