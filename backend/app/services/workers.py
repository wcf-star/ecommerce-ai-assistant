import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from threading import Event, Thread

from sqlalchemy import select, event, delete, text
from datetime import datetime, timedelta, timezone
from app.db.session import Base, engine, SessionLocal
from app.models.runtime import Attachment, GraphState, ReportJob
from app.models.workflow import KnowledgeDocument
from app.models.knowledge import ManualDocument
from app.services.report import run_job
from app.services.hybrid import sync_index

log = logging.getLogger(__name__)


index_changed = Event()


@event.listens_for(SessionLocal, "before_flush")
def track_knowledge(session, *_):
    if any(isinstance(row, (KnowledgeDocument, ManualDocument))
           for row in session.new | session.dirty | session.deleted):
        session.info["sync_documents"] = True


@event.listens_for(SessionLocal, "after_commit")
def signal_index(session):
    if session.info.pop("sync_documents", False):
        index_changed.set()


def index_loop(stop):
    from app.api.routes.knowledge import documents
    while not stop.is_set():
        index_changed.clear()
        delay = 300
        try:
            # Other instances and direct SQL imports are reconciled by the periodic pass.
            with engine.connect() as conn:
                if conn.scalar(text("SELECT GET_LOCK('qa_index_sync', 0)")):
                    try:
                        with SessionLocal() as db:
                            rows = list(documents(db, active_only=True))
                        sync_index(rows)
                    finally:
                        conn.execute(text("SELECT RELEASE_LOCK('qa_index_sync')"))
                else:
                    delay = 15
        except Exception as exc:
            log.warning("Index sync deferred: %s", type(exc).__name__)
            delay = 45
        if not stop.is_set():
            index_changed.wait(delay)


def report_loop(stop):
    running = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        while not stop.is_set():
            try:
                for token, task in list(running.items()):
                    if task.done():
                        del running[token]
                        task.result()
                with SessionLocal() as db:
                    tokens = db.scalars(select(ReportJob.id).where(ReportJob.state == "pending")
                                        .order_by(ReportJob.created_at).limit(12)).all()
                for token in tokens:
                    if len(running) < 3 and token not in running:
                        running[token] = pool.submit(run_job, token)
            except Exception:
                log.exception("Report worker will retry")
            stop.wait(2)


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine, tables=[Attachment.__table__, ReportJob.__table__, GraphState.__table__])
    with SessionLocal.begin() as db:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        db.execute(delete(ReportJob).where(ReportJob.state != "pending", ReportJob.updated_at < cutoff))
    stop = Event()
    threads = [Thread(target=fn, args=(stop,), daemon=True) for fn in (index_loop, report_loop)]
    for thread in threads:
        thread.start()
    try:
        yield
    finally:
        stop.set()
        index_changed.set()
        for thread in threads:
            thread.join(timeout=1)
