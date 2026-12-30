import asyncio
import hashlib
import logging
import re
from pathlib import Path
from time import time, perf_counter
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException, WebSocket, WebSocketDisconnect
from app.agents.state_store import shared_state, snapshot, turn_lock
from app.models.runtime import GraphState
from langgraph.types import Command
from sqlalchemy import select, func

from app.agents.graph import build
from app.agents.context import conversation_context
from app.agents.tools import TOOLS
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.chat import Conversation, DemoRecord, ChatProduct
from app.models.workflow import KnowledgeDocument, ReviewTask
from app.models.material import MaterialDraft

router = APIRouter(prefix="/chat", tags=["chat"])
Owner = Annotated[str, Header(alias="X-Chat-Key", pattern="^[a-f0-9]{64}$")]
running = set()
checkpoint_path = Path(__file__).resolve().parents[3] / ".agent-state" / "threads.sqlite"


def now():
    return int(time()*1000)


def owner_id(key):
    return hashlib.sha256(key.encode()).hexdigest()


def load(db, owner, cid):
    row = db.get(Conversation, cid)
    if not row or row.owner != owner:
        raise HTTPException(404, "未找到会话")
    return row


def products(db):
    rows = db.execute(select(KnowledgeDocument.task_id, KnowledgeDocument.version,
                             KnowledgeDocument.title, MaterialDraft.input_payload["category"].as_string())
                      .join(ReviewTask, ReviewTask.id == KnowledgeDocument.task_id)
                      .join(MaterialDraft, MaterialDraft.id == ReviewTask.draft_id)
                      .where(KnowledgeDocument.status == "active").order_by(KnowledgeDocument.id.desc()))
    return {tid: dict(id=tid, version=v, name=t.rsplit(" · ", 1)[0], category=c) for tid,v,t,c in rows}


def view(row, binding=None):
    return {"id": row.id, "productId": binding.task_id if binding else None, "version": binding.version if binding else None, "start": row.started, "messages": row.messages, "pending": row.pending}


@router.get("/sessions")
def sessions(key: Owner):
    with SessionLocal() as db:
        c = Conversation
        rows = db.execute(select(c.id, c.started, c.pending, ChatProduct.task_id, ChatProduct.version,
                          func.substr(c.messages[0]["text"].as_string(), 1, 80).label("preview"))
                          .outerjoin(ChatProduct, ChatProduct.conversation_id == c.id)
                          .where(c.owner == owner_id(key)).order_by(c.updated_at.desc(), c.started.desc()))
        return {"products": list(products(db).values()), "sessions": [
            dict(id=r.id, start=r.started, pending=r.pending, productId=r.task_id, version=r.version,
                 preview=r.preview) for r in rows], "model": get_settings().model_name,
                "tools": list(TOOLS), "demo": {d.name: d.data for d in db.scalars(select(DemoRecord))}}


@router.get("/sessions/{cid}/messages")
def messages(cid: str, key: Owner):
    with SessionLocal() as db:
        return load(db, owner_id(key), cid).messages


@router.post("/sessions")
def create(key: Owner, product_id: int | None = None):
    with SessionLocal.begin() as db:
        row = Conversation(id=str(uuid4()), owner=owner_id(key), started=now(), messages=[], pending=False)
        db.add(row)
        binding = None
        if product_id is not None:
            product = products(db).get(product_id)
            if not product:
                raise HTTPException(404, "商品未生效")
            binding = ChatProduct(conversation_id=row.id, task_id=product_id, version=product["version"])
            db.add(binding)
        return view(row, binding)


@router.post("/sessions/{cid}/feedback")
def feedback(cid: str, payload: dict, key: Owner):
    with SessionLocal.begin() as db:
        row = load(db, owner_id(key), cid)
        messages = list(row.messages)
        index = payload.get("index")
        if (type(index) is not int or not 0 <= index < len(messages) or messages[index].get("user")
                or payload.get("vote") not in ["up", "down"]):
            raise HTTPException(422, "无效反馈")
        messages[index] = {**messages[index], "vote": payload["vote"], "comment": str(payload.get("comment", ""))[:200]}
        row.messages = messages


def execute(owner, cid, text, resume, emit):
    started = perf_counter()
    with SessionLocal() as db:
        row = load(db, owner, cid)
        if row.pending != resume:
            raise ValueError("会话状态已更新，请刷新")
        binding = db.get(ChatProduct, cid)
        product = products(db).get(binding.task_id) if binding else None
        if binding and (not product or product["version"] != binding.version):
            raise ValueError("商品版本已更新，请新建会话")
        history, constraints = conversation_context(row.messages)
    trace = []

    def record(event):
        if event["type"] == "step":
            trace.append(event)
        emit(event)

    config = {"configurable": {"thread_id": cid}, "recursion_limit": 32}
    request = Command(resume=text) if resume else {
        "product": product, "question": text, "history": history, "results": [], "calls": [], "sources": [],
        "constraints": constraints, "answer": "", "retries": 0, "reason": "", "tokens": 0,
    }
    asked = now()
    with shared_state(cid, config, resume, checkpoint_path) as saver:
        graph = build(saver, record)
        if resume and not graph.get_state(config).next:
            raise ValueError("没有待处理的中断")
        state = graph.invoke(request, config)
        pending = bool(graph.get_state(config).next)
        payload = snapshot(saver, config)
    if resume:
        record({"type":"step", "name":"人工确认", "ms":round((perf_counter()-started)*1000), "summary":"已恢复会话"})
    answer = (state.get("reason") or "需要人工处理") + "，已暂停，等待人工回复。" if pending else state["answer"]
    message = {"text": answer, "sources": state.get("sources", []), "time": now(),
               "trace": trace, "ms": round((perf_counter()-started)*1000),
               "tokens": 0 if resume else state.get("tokens", 0), "human": resume, "paused": pending}
    with SessionLocal.begin() as db:
        row = load(db, owner, cid)
        db.merge(GraphState(id=cid, payload=payload))
        row.pending = pending
        row.messages = row.messages + ([] if resume else [{"user": True, "text": text, "time": asked}]) + [message]
    return message


@router.websocket("/ws")
async def chat_ws(ws: WebSocket):
    await ws.accept()
    try:
        payload = await asyncio.wait_for(ws.receive_json(), 15)
        cid, key = payload.get("id"), payload.get("key")
        resume = payload.get("resume") is True
        text = str(payload.get("text") or "").strip()
        if (not re.fullmatch("[a-f0-9]{64}", str(key)) or not re.fullmatch("[a-f0-9-]{36}", str(cid))
                or not 0 < len(text) <= (2000 if resume else 200) or cid in running):
            await ws.send_json({"type": "error", "text": "请求无效或会话正在处理"})
            return
        running.add(cid)
        try:
            loop = asyncio.get_running_loop()
            events = asyncio.Queue()

            def emit(event):
                loop.call_soon_threadsafe(events.put_nowait, event)

            def run():
                try:
                    with turn_lock(cid):
                        return execute(owner_id(key), cid, text, resume, emit)
                finally:
                    emit(None)

            worker = asyncio.create_task(asyncio.to_thread(run))
            try:
                while (event := await events.get()) is not None:
                    await ws.send_json(event)
            finally:
                message = await worker
            await ws.send_json({"type": "done", "message": message})
        finally:
            running.discard(cid)
    except WebSocketDisconnect:
        return
    except Exception as exc:
        logging.getLogger(__name__).warning("智能体请求失败 %s", type(exc).__name__)
        await ws.send_json({"type": "error", "text": "会话或模型服务暂不可用，请刷新后重试。"})
    finally:
        await ws.close()
