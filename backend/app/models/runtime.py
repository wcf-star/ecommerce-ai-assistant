from sqlalchemy import JSON, String, LargeBinary, UniqueConstraint
from sqlalchemy.dialects.mysql import LONGBLOB
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from app.models.common import TimestampMixin


class ReportJob(TimestampMixin, Base):
    __tablename__ = "market_report_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    category: Mapped[str] = mapped_column(String(160))
    active_category: Mapped[str | None] = mapped_column(String(160), unique=True)
    refresh: Mapped[bool]
    state: Mapped[str] = mapped_column(String(16), index=True)
    result: Mapped[dict | None] = mapped_column(JSON)


class Attachment(TimestampMixin, Base):
    __tablename__ = "market_report_links"
    __table_args__ = (UniqueConstraint("report_id", "page"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int]
    page: Mapped[str] = mapped_column(String(32))


class GraphState(Base):
    __tablename__ = "agent_graph_state"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[bytes] = mapped_column(LargeBinary().with_variant(LONGBLOB(), "mysql"))
