import os

base_dir = r"d:\React\Internship Retrive"

files = {}

files["backend/app/models/base.py"] = """
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID

Base = declarative_base()

class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4, index=True)

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None, index=True)
"""

files["backend/app/models/entities.py"] = """
import uuid
from enum import Enum as PyEnum
from typing import List, Optional
from datetime import datetime
from sqlalchemy import String, Integer, Text, ForeignKey, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, UUIDMixin, TimestampMixin, SoftDeleteMixin

class ProcessingStatus(str, PyEnum):
    PENDING = "PENDING"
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
    
    recruiters: Mapped[List["Recruiter"]] = relationship("Recruiter", back_populates="company", cascade="all, delete-orphan")
    internships: Mapped[List["Internship"]] = relationship("Internship", back_populates="company", cascade="all, delete-orphan")

class Recruiter(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "recruiters"
    
    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String)
    linkedin_profile_url: Mapped[str] = mapped_column(String, unique=True, index=True)
    current_role: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    company: Mapped["Company"] = relationship("Company", back_populates="recruiters")
    internships: Mapped[List["Internship"]] = relationship("Internship", back_populates="recruiter", cascade="all, delete-orphan")

class RawPost(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "raw_posts"
    
    linkedin_post_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    author_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    author_profile_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    post_text: Mapped[str] = mapped_column(Text)
    raw_html: Mapped[str] = mapped_column(Text)
    processing_status: Mapped[ProcessingStatus] = mapped_column(Enum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True)
    
    internship: Mapped[Optional["Internship"]] = relationship("Internship", back_populates="raw_post", uselist=False, cascade="all, delete-orphan")

class Internship(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "internships"
    
    raw_post_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("raw_posts.id", ondelete="CASCADE"), unique=True)
    company_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True)
    recruiter_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("recruiters.id", ondelete="SET NULL"), nullable=True, index=True)
    
    title: Mapped[str] = mapped_column(String, index=True)
    location: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    apply_link: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    opportunity_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    status: Mapped[InternshipStatus] = mapped_column(Enum(InternshipStatus), default=InternshipStatus.NEW, index=True)
    
    raw_post: Mapped["RawPost"] = relationship("RawPost", back_populates="internship")
    company: Mapped[Optional["Company"]] = relationship("Company", back_populates="internships")
    recruiter: Mapped[Optional["Recruiter"]] = relationship("Recruiter", back_populates="internships")
    notifications: Mapped[List["Notification"]] = relationship("Notification", back_populates="internship", cascade="all, delete-orphan")

class Notification(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "notifications"
    
    internship_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("internships.id", ondelete="CASCADE"), index=True)
    recipient_role: Mapped[str] = mapped_column(String)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    internship: Mapped["Internship"] = relationship("Internship", back_populates="notifications")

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
"""

files["backend/app/models/__init__.py"] = """
from app.models.base import Base
from app.models.entities import Company, Recruiter, RawPost, Internship, Notification, EmailLog, SystemLog

__all__ = ["Base", "Company", "Recruiter", "RawPost", "Internship", "Notification", "EmailLog", "SystemLog"]
"""

files["backend/app/repositories/base.py"] = """
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union
from uuid import UUID
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)

class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    async def get(self, db: AsyncSession, id: Any) -> Optional[ModelType]:
        query = select(self.model).where(self.model.id == id)
        if hasattr(self.model, "deleted_at"):
            query = query.where(self.model.deleted_at.is_(None))
        result = await db.execute(query)
        return result.scalar_first()

    async def get_multi(
        self, db: AsyncSession, *, skip: int = 0, limit: int = 100, filters: dict = None
    ) -> List[ModelType]:
        query = select(self.model)
        if hasattr(self.model, "deleted_at"):
            query = query.where(self.model.deleted_at.is_(None))
        if filters:
            for attr, value in filters.items():
                query = query.where(getattr(self.model, attr) == value)
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = obj_in.model_dump()
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def update(
        self, db: AsyncSession, *, db_obj: ModelType, obj_in: Union[UpdateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        obj_data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump(exclude_unset=True)
        for field, value in obj_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def remove(self, db: AsyncSession, *, id: UUID) -> Optional[ModelType]:
        obj = await self.get(db, id)
        if obj:
            if hasattr(self.model, "deleted_at"):
                from sqlalchemy.sql import func
                obj.deleted_at = func.now()
                db.add(obj)
            else:
                await db.execute(delete(self.model).where(self.model.id == id))
            await db.commit()
        return obj
"""

files["backend/app/repositories/__init__.py"] = ""

files["backend/app/schemas/base.py"] = """
from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict

class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class UUIDSchema(BaseSchema):
    id: UUID

class TimestampSchema(BaseSchema):
    created_at: datetime
    updated_at: datetime

class SoftDeleteSchema(BaseSchema):
    deleted_at: Optional[datetime] = None
"""

files["backend/app/schemas/entities.py"] = """
from typing import Optional
from app.schemas.base import BaseSchema, UUIDSchema, TimestampSchema, SoftDeleteSchema
from app.models.entities import ProcessingStatus

class CompanyBase(BaseSchema):
    name: str
    linkedin_url: Optional[str] = None
    reputation_tier: Optional[int] = None

class CompanyCreate(CompanyBase):
    pass

class CompanyUpdate(CompanyBase):
    name: Optional[str] = None

class CompanyResponse(CompanyBase, UUIDSchema, TimestampSchema, SoftDeleteSchema):
    pass

class RawPostBase(BaseSchema):
    linkedin_post_id: str
    author_name: Optional[str] = None
    author_profile_url: Optional[str] = None
    post_text: str
    raw_html: str
    processing_status: ProcessingStatus = ProcessingStatus.PENDING

class RawPostCreate(RawPostBase):
    pass

class RawPostUpdate(RawPostBase):
    pass

class RawPostResponse(RawPostBase, UUIDSchema, TimestampSchema, SoftDeleteSchema):
    pass
"""

files["backend/app/schemas/__init__.py"] = ""

files["backend/alembic/env.py"] = """
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from sqlalchemy import engine
from alembic import context
import asyncio

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from app.models import Base
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection: engine.Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    from sqlalchemy.ext.asyncio import AsyncEngine
    async_connectable = AsyncEngine(connectable)
    async with async_connectable.begin() as connection:
        await connection.run_sync(do_run_migrations)

def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
"""

files["backend/tests/backend/conftest.py"] = """
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.base import Base

@pytest_asyncio.fixture
async def engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(engine):
    async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_session() as session:
        yield session
"""

files["backend/tests/backend/unit/test_models.py"] = """
import pytest
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Company, RawPost, ProcessingStatus

@pytest.mark.asyncio
async def test_create_company(db_session: AsyncSession):
    company = Company(name="Test Corp", linkedin_url="test.com", reputation_tier=1)
    db_session.add(company)
    await db_session.commit()
    await db_session.refresh(company)
    
    assert company.id is not None
    assert isinstance(company.id, UUID)
    assert company.name == "Test Corp"
    assert company.created_at is not None
    assert company.deleted_at is None

@pytest.mark.asyncio
async def test_raw_post_default_status(db_session: AsyncSession):
    post = RawPost(linkedin_post_id="123", post_text="Hiring", raw_html="<b>Hiring</b>")
    db_session.add(post)
    await db_session.commit()
    await db_session.refresh(post)
    
    assert post.processing_status == ProcessingStatus.PENDING
"""

files["backend/tests/backend/unit/test_repositories.py"] = """
import pytest
from app.repositories.base import BaseRepository
from app.models.entities import Company
from app.schemas.entities import CompanyCreate, CompanyUpdate

class CompanyRepository(BaseRepository[Company, CompanyCreate, CompanyUpdate]):
    pass

@pytest.mark.asyncio
async def test_repository_crud(db_session):
    repo = CompanyRepository(Company)
    
    company_in = CompanyCreate(name="Repo Corp", reputation_tier=2)
    company = await repo.create(db_session, obj_in=company_in)
    assert company.name == "Repo Corp"
    assert company.id is not None
    
    fetched = await repo.get(db_session, company.id)
    assert fetched.id == company.id
    
    company_update = CompanyUpdate(name="Updated Corp")
    updated = await repo.update(db_session, db_obj=company, obj_in=company_update)
    assert updated.name == "Updated Corp"
    
    await repo.remove(db_session, id=company.id)
    deleted = await repo.get(db_session, company.id)
    assert deleted is None
"""

files["backend/requirements.txt"] = """
fastapi
uvicorn
pydantic
pydantic-settings
sqlalchemy
python-dotenv
asyncpg
python-json-logger
alembic
aiosqlite
pytest-asyncio
"""

for filepath, content in files.items():
    full_path = os.path.join(base_dir, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\\n")
