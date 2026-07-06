from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class JobHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "job_history"

    job_name: Mapped[str] = mapped_column(String, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String, index=True)  # SUCCESS, FAILED
    retries: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SystemLock(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "system_locks"

    lock_name: Mapped[str] = mapped_column(String, unique=True, index=True)
    owner_id: Mapped[str] = mapped_column(String)  # ID of the process holding the lock
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
