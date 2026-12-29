"""Commit the latest resumable graph checkpoint atomically with each chat turn."""
from contextlib import contextmanager
import json
import zlib
from base64 import b64decode, b64encode

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from sqlalchemy import text

from app.db.session import SessionLocal, engine
from app.models.runtime import GraphState


def snapshot(saver, config):
    item = saver.get_tuple(config)
    kind, raw = saver.serde.dumps_typed((item.checkpoint, item.metadata, item.pending_writes))
    return zlib.compress(json.dumps([kind, b64encode(raw).decode()]).encode())


def restore(payload, config):
    saver = MemorySaver()
    kind, raw = json.loads(zlib.decompress(payload))
    checkpoint, metadata, writes = saver.serde.loads_typed((kind, b64decode(raw)))
    cfg = saver.put({"configurable": {**config["configurable"], "checkpoint_ns": ""}},
                    checkpoint, metadata, checkpoint["channel_versions"])
    grouped = {}
    for task, channel, value in writes or []:
        grouped.setdefault(task, []).append((channel, value))
    for task, entries in grouped.items():
        saver.put_writes(cfg, entries, task)
    return saver


@contextmanager
def shared_state(cid, config, resume, legacy):
    with SessionLocal() as db:
        row = db.get(GraphState, cid)
        payload = row.payload if row else None
    if not payload and resume and legacy.is_file():
        with SqliteSaver.from_conn_string(str(legacy)) as old:
            if old.get_tuple(config):
                payload = snapshot(old, config)
    saver = restore(payload, config) if payload else MemorySaver()
    with saver:
        yield saver


@contextmanager
def turn_lock(cid):
    with engine.connect() as conn:
        params = {"key": "chat:" + cid}
        if not conn.scalar(text("SELECT GET_LOCK(:key, 0)"), params):
            raise ValueError("会话正在处理")
        try:
            yield
        finally:
            conn.execute(text("SELECT RELEASE_LOCK(:key)"), params)
