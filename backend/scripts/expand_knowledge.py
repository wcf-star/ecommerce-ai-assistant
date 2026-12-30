"""Widen the existing manual document column without replacing rows."""
from sqlalchemy import inspect
from app.db.session import engine

if __name__ == "__main__":
    with engine.begin() as conn:
        col = next(c for c in inspect(conn).get_columns("knowledge_uploads") if c["name"] == "content")
        if col["type"].__class__.__name__.upper() == "TEXT":
            conn.exec_driver_sql("ALTER TABLE knowledge_uploads MODIFY content MEDIUMTEXT NOT NULL")
        print(next(c["type"] for c in inspect(conn).get_columns("knowledge_uploads") if c["name"] == "content"))
