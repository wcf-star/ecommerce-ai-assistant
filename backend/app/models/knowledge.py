from sqlalchemy import String, Text
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin


class ManualDocument(TimestampMixin, Base):
    __tablename__ = "knowledge_uploads"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(32))
    content: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"))
    status: Mapped[str] = mapped_column(String(16), default="active")
    source = "手动上传"
    actor = "手动操作"
    task_id = None
    version = None


class KnowledgeCategory(Base):
    __tablename__ = "knowledge_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(24), unique=True)
