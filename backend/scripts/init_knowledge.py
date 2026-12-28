"""仅创建知识库增量表，保留已有审核及发布数据。"""
from app.db.session import Base, engine
from app.models.knowledge import KnowledgeCategory, ManualDocument

if __name__ == "__main__":
    Base.metadata.create_all(engine, tables=[KnowledgeCategory.__table__, ManualDocument.__table__])
