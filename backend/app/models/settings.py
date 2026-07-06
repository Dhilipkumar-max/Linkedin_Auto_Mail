import uuid
from enum import Enum as PyEnum
from typing import Optional, Any
from sqlalchemy import String, Enum, Uuid, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, UUIDMixin, TimestampMixin

class SettingCategory(str, PyEnum):
    LINKEDIN = "LINKEDIN"
    AI = "AI"
    SCHEDULER = "SCHEDULER"
    EMAIL = "EMAIL"
    NOTIFICATIONS = "NOTIFICATIONS"
    DASHBOARD = "DASHBOARD"
    APPLICATION = "APPLICATION"

class SystemSetting(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "system_settings"
    
    key: Mapped[str] = mapped_column(String, unique=True, index=True)
    value: Mapped[Any] = mapped_column(JSON)
    category: Mapped[SettingCategory] = mapped_column(Enum(SettingCategory), index=True)
    description: Mapped[str] = mapped_column(String)
    default_value: Mapped[Any] = mapped_column(JSON)
    validation_rules: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    
    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
