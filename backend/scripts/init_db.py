"""创建所有数据库表（骨架阶段；后续可换成 Alembic 迁移）。

用法（在 backend/ 目录下）：
    .venv/Scripts/python.exe -m scripts.init_db
"""

import app.models  # noqa: F401  确保模型注册到 Base.metadata
from app.db.session import Base, engine, SessionLocal
from app.services.workflow import backfill
from scripts.init_agent import seed


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as session:
        backfill(session)
        seed(session)
    tables = sorted(Base.metadata.tables.keys())
    print("已创建表：")
    for name in tables:
        print(f"  - {name}")


if __name__ == "__main__":
    main()
