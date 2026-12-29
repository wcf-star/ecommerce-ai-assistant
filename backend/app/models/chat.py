from sqlalchemy import BigInteger, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from app.models.common import TimestampMixin


class Conversation(TimestampMixin, Base):
    __tablename__ = "agent_conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64), index=True)
    started: Mapped[int] = mapped_column(BigInteger)
    messages: Mapped[list] = mapped_column(JSON, default=list)
    pending: Mapped[bool] = mapped_column(default=False)


class ChatProduct(Base):
    __tablename__ = "agent_product_context"
    conversation_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[int]
    version: Mapped[int]


class DemoRecord(Base):
    __tablename__ = "agent_demo_records"
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
