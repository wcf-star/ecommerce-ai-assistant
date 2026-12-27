from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin


class MarketStats(TimestampMixin, Base):
    """基础统计结果（每次分析生成一个新版本，便于追溯与重新分析）。"""

    __tablename__ = "market_stats"
    __table_args__ = (UniqueConstraint("category_id", "version", name="uq_market_stats_category_version"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(nullable=False, default=1)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, comment="统计结果 JSON")


class MarketReport(TimestampMixin, Base):
    """AI 生成的分析报告（markdown + 证据），与原始数据、统计结果分离存储。"""

    __tablename__ = "market_reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    model_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str | None] = mapped_column(String(256), nullable=True)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON, nullable=True, comment="报告引用的结构化证据")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="generated")


class CategoryDimension(TimestampMixin, Base):
    """品类维度词表（卖点/关注点/差评触发词），按品类动态维护。"""

    __tablename__ = "category_dimensions"
    __table_args__ = (
        UniqueConstraint("category_id", "dimension_type", "name", name="uq_dimension_cat_type_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    dimension_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="aspect/need/risk")
    name: Mapped[str] = mapped_column(String(64), nullable=False)
