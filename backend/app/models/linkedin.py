from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class SessionStatus(str, PyEnum):
    VALID = "VALID"
    EXPIRED = "EXPIRED"
    LOGIN_REQUIRED = "LOGIN_REQUIRED"
    CAPTCHA_DETECTED = "CAPTCHA_DETECTED"
    UNKNOWN = "UNKNOWN"


class LinkedInSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "linkedin_sessions"

    # We enforce a single row by a static ID, or we just allow multiple and pick the active one.
    # The requirement says "Only one browser session may exist at any time."
    # We will enforce this via the service layer.

    current_status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus), default=SessionStatus.UNKNOWN, index=True
    )
    created_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    last_validation: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_activity: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_reload_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    total_active_time: Mapped[int] = mapped_column(Integer, default=0)  # Total seconds
    validation_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)

    # Secure storage on disk instead of DB
    state_file_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Deprecated / ignored
    cookies_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
