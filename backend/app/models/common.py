from datetime import datetime, timedelta, timezone
from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


def display_time(value: datetime | None) -> str | None:
    # MySQL 和 SQLite 的服务端时间均使用 UTC。
    if value is None:
        return None
    china = timezone(timedelta(hours=8))
    return value.replace(tzinfo=timezone.utc).astimezone(china).strftime("%Y-%m-%d %H:%M:%S")
