from decimal import Decimal

from sqlalchemy import BigInteger, ForeignKey, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin


class CompetitorProduct(TimestampMixin, Base):
    """竞品商品主表，按 (category_id, source_item_id) 去重。"""

    __tablename__ = "competitor_products"
    __table_args__ = (
        UniqueConstraint("category_id", "source_item_id", name="uq_competitor_category_item"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    source_item_id: Mapped[str] = mapped_column(String(64), nullable=False, comment="采集源商品ID")
    rank: Mapped[int | None] = mapped_column(nullable=True, comment="采集排名")
    title: Mapped[str] = mapped_column(String(512), nullable=False, comment="商品标题")
    sub_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    price_yuan: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, comment="价格(元)")
    price_desc: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="价格说明，如 补贴后")
    sales_count: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="付款人数(解析后整数)")
    sales_count_raw: Mapped[str] = mapped_column(String(64), nullable=False, comment="付款人数原始文本")
    shop_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    main_image_original: Mapped[str | None] = mapped_column(Text, nullable=True)
    main_image_local: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="本地主图相对路径")
    search_card_image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_total: Mapped[int | None] = mapped_column(nullable=True, comment="评价总数")
    review_count_fuzzy: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="评价模糊数，如 900+")
    item_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list] = mapped_column(JSON, nullable=True, comment="商品标签(JSON)")


class ProductReview(TimestampMixin, Base):
    """竞品评价，与商品一对多。"""

    __tablename__ = "product_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("competitor_products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user: Mapped[str | None] = mapped_column(String(64), nullable=True)
    review_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sku: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    photos: Mapped[list] = mapped_column(JSON, nullable=True, comment="评价图片(JSON)")
    seller_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    append_comment: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="追评(JSON)")
