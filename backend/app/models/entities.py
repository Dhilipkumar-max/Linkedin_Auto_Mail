import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class ProcessingStatus(str, PyEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class InternshipStatus(str, PyEnum):
    NEW = "NEW"
    NOTIFIED = "NOTIFIED"
    ACTIONED = "ACTIONED"
    REJECTED = "REJECTED"


class LogLevel(str, PyEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    FATAL = "FATAL"


class Company(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    reputation_tier: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    recruiters: Mapped[List["Recruiter"]] = relationship(
        "Recruiter", back_populates="company", cascade="all, delete-orphan"
    )
    internships: Mapped[List["Internship"]] = relationship(
        "Internship", back_populates="company", cascade="all, delete-orphan"
    )


class Recruiter(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "recruiters"

    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String)
    linkedin_profile_url: Mapped[str] = mapped_column(String, unique=True, index=True)
    current_role: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    headline: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    profile_image_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    member_id: Mapped[Optional[str]] = mapped_column(String, nullable=True, index=True)
    public_identifier: Mapped[Optional[str]] = mapped_column(String, nullable=True, index=True)

    company: Mapped[Optional["Company"]] = relationship("Company", back_populates="recruiters")
    internships: Mapped[List["Internship"]] = relationship(
        "Internship", back_populates="recruiter", cascade="all, delete-orphan"
    )


class RawPost(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "raw_posts"

    source_platform: Mapped[str] = mapped_column(String, default="LinkedIn")
    linkedin_post_url: Mapped[str] = mapped_column(String, unique=True, index=True)
    post_author_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    author_profile_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text)
    raw_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    posted_time_text: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    collected_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    search_keyword: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    discovery_method: Mapped[str] = mapped_column(String)

    processing_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True
    )

    internship: Mapped[Optional["Internship"]] = relationship(
        "Internship",
        back_populates="raw_post",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Internship(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "internships"

    raw_post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("raw_posts.id", ondelete="CASCADE"), unique=True
    )
    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True
    )
    recruiter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("recruiters.id", ondelete="SET NULL"), nullable=True, index=True
    )

    title: Mapped[str] = mapped_column(String, index=True)
    location: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    apply_link: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    opportunity_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, index=True
    )
    status: Mapped[InternshipStatus] = mapped_column(
        Enum(InternshipStatus), default=InternshipStatus.NEW, index=True
    )
    recruiter_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True
    )
    ai_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True
    )
    notification_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True
    )
    
    # AI Enrichment Fields
    short_summary: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    required_skills: Mapped[Optional[str]] = mapped_column(String, nullable=True) # JSON stored as string for SQLite compatibility without heavy migrations
    preferred_skills: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    technology_stack: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    work_mode: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    confidence_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reasoning_summary: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    ai_prompt_hash: Mapped[Optional[str]] = mapped_column(String, nullable=True, index=True)

    raw_post: Mapped["RawPost"] = relationship("RawPost", back_populates="internship")
    company: Mapped[Optional["Company"]] = relationship(
        "Company", back_populates="internships"
    )
    recruiter: Mapped[Optional["Recruiter"]] = relationship(
        "Recruiter", back_populates="internships"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification", back_populates="internship", cascade="all, delete-orphan"
    )


class Notification(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "notifications"

    internship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("internships.id", ondelete="CASCADE"), index=True
    )
    recipient_role: Mapped[str] = mapped_column(String)
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    
    # Notification fields
    status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True
    )
    notification_type: Mapped[str] = mapped_column(String, default="IMMEDIATE")
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    internship: Mapped["Internship"] = relationship(
        "Internship", back_populates="notifications"
    )


class EmailLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "email_logs"

    recipient: Mapped[str] = mapped_column(String, index=True)
    subject: Mapped[str] = mapped_column(String)
    delivery_status: Mapped[str] = mapped_column(String, index=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SystemLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "system_logs"

    log_level: Mapped[LogLevel] = mapped_column(Enum(LogLevel), index=True)
    module_name: Mapped[str] = mapped_column(String, index=True)
    message: Mapped[str] = mapped_column(Text)
    error_trace: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
