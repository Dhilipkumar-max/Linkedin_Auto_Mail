import os

base_dir = r"d:\React\Internship Retrive"

files = {}

files["backend/app/models/user.py"] = """
import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, Integer, Enum, Uuid, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, UUIDMixin, TimestampMixin, SoftDeleteMixin

class UserRole(str, PyEnum):
    ADMIN = "ADMIN"
    PLACEMENT_OFFICER = "PLACEMENT_OFFICER"
    VIEWER = "VIEWER"

class User(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    
    full_name: Mapped[str] = mapped_column(String, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.VIEWER, index=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    version: Mapped[int] = mapped_column(Integer, default=1)
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
"""

files["backend/app/models/__init__.py"] = """
from app.models.base import Base
from app.models.entities import Company, Recruiter, RawPost, Internship, Notification, EmailLog, SystemLog
from app.models.user import User, UserRole

__all__ = ["Base", "Company", "Recruiter", "RawPost", "Internship", "Notification", "EmailLog", "SystemLog", "User", "UserRole"]
"""

files["backend/app/utils/security.py"] = """
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
"""
files["backend/app/utils/__init__.py"] = ""

files["backend/app/schemas/user.py"] = """
from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, EmailStr, constr, model_validator, Field
from app.schemas.base import BaseSchema, UUIDSchema, TimestampSchema, SoftDeleteSchema
from app.models.user import UserRole

class UserBase(BaseSchema):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    role: UserRole = UserRole.VIEWER
    is_active: bool = True
    is_verified: bool = False
    
    @model_validator(mode="before")
    def lowercase_email(cls, values):
        if isinstance(values, dict) and "email" in values:
            values["email"] = values["email"].lower()
        return values

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")

class UserUpdate(BaseSchema):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=8)

    @model_validator(mode="before")
    def lowercase_email(cls, values):
        if isinstance(values, dict) and "email" in values and values["email"] is not None:
            values["email"] = values["email"].lower()
        return values

class UserResponse(UserBase, UUIDSchema, TimestampSchema, SoftDeleteSchema):
    last_login: Optional[datetime] = None
    failed_login_attempts: int
    locked_until: Optional[datetime] = None
    version: int
    
    class Config:
        from_attributes = True
"""

files["backend/app/repositories/user.py"] = """
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.base import BaseRepository
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate

class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    async def get_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        query = select(User).where(User.email == email.lower(), User.deleted_at.is_(None))
        result = await db.execute(query)
        return result.scalar_first()

user_repo = UserRepository(User)
"""

files["backend/app/services/user.py"] = """
from uuid import UUID
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.repositories.user import user_repo
from app.utils.security import hash_password

class UserService:
    @staticmethod
    async def get_user(db: AsyncSession, user_id: UUID) -> User:
        user = await user_repo.get(db, user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return user

    @staticmethod
    async def get_users(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[User]:
        return await user_repo.get_multi(db, skip=skip, limit=limit)

    @staticmethod
    async def create_user(db: AsyncSession, user_in: UserCreate) -> User:
        existing_user = await user_repo.get_by_email(db, user_in.email)
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
            
        obj_in_data = user_in.model_dump(exclude={"password"})
        obj_in_data["password_hash"] = hash_password(user_in.password)
        
        db_obj = User(**obj_in_data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update_user(db: AsyncSession, user_id: UUID, user_in: UserUpdate) -> User:
        user = await UserService.get_user(db, user_id)
        
        if user_in.email and user_in.email != user.email:
            existing_user = await user_repo.get_by_email(db, user_in.email)
            if existing_user:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
                
        update_data = user_in.model_dump(exclude_unset=True, exclude={"password"})
        if user_in.password:
            update_data["password_hash"] = hash_password(user_in.password)
            
        update_data["version"] = user.version + 1
            
        return await user_repo.update(db, db_obj=user, obj_in=update_data)

    @staticmethod
    async def delete_user(db: AsyncSession, user_id: UUID) -> User:
        user = await UserService.get_user(db, user_id)
        await user_repo.remove(db, id=user_id)
        return user
"""
files["backend/app/services/__init__.py"] = ""

files["backend/app/api/users.py"] = """
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.services.user import UserService

router = APIRouter()

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db_session)
):
    return await UserService.create_user(db, user_in)

@router.get("/", response_model=List[UserResponse])
async def get_users(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db_session)
):
    return await UserService.get_users(db, skip=skip, limit=limit)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db_session)
):
    return await UserService.get_user(db, user_id)

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db_session)
):
    return await UserService.update_user(db, user_id, user_in)

@router.delete("/{user_id}", response_model=UserResponse)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db_session)
):
    return await UserService.delete_user(db, user_id)
"""

files["backend/app/main.py"] = """
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.logger import setup_logger
from app.core.constants import PROJECT_NAME, API_PREFIX
from app.health.router import router as health_router
from app.api.users import router as users_router

setup_logger()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=PROJECT_NAME,
    version=settings.app_version,
    description="Backend API for internwatch-ai"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=API_PREFIX, tags=["Health"])
app.include_router(users_router, prefix=f"{API_PREFIX}/users", tags=["Users"])

@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Application starting up", extra={"environment": settings.environment})
"""

files["backend/tests/backend/unit/test_users.py"] = """
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.schemas.user import UserCreate, UserUpdate
from app.services.user import UserService
from app.utils.security import verify_password
from app.models.user import UserRole, User

@pytest.mark.asyncio
async def test_create_user(db_session: AsyncSession):
    user_in = UserCreate(full_name="John Doe", email="JOHN@example.com", password="SecurePassword123", role=UserRole.ADMIN)
    user = await UserService.create_user(db_session, user_in)
    
    assert user.id is not None
    assert user.full_name == "John Doe"
    assert user.email == "john@example.com"
    assert user.role == UserRole.ADMIN
    assert verify_password("SecurePassword123", user.password_hash)

@pytest.mark.asyncio
async def test_duplicate_email(db_session: AsyncSession):
    user_in1 = UserCreate(full_name="Jane", email="jane@example.com", password="password123")
    await UserService.create_user(db_session, user_in1)
    
    user_in2 = UserCreate(full_name="Jane Clone", email="JANE@example.com", password="password123")
    with pytest.raises(HTTPException) as exc:
        await UserService.create_user(db_session, user_in2)
    assert exc.value.status_code == 400
    assert exc.value.detail == "Email already registered"

@pytest.mark.asyncio
async def test_user_crud(db_session: AsyncSession):
    user_in = UserCreate(full_name="CRUD User", email="crud@example.com", password="password123")
    user = await UserService.create_user(db_session, user_in)
    
    fetched = await UserService.get_user(db_session, user.id)
    assert fetched.email == "crud@example.com"
    
    update_in = UserUpdate(full_name="CRUD Updated")
    updated = await UserService.update_user(db_session, user.id, update_in)
    assert updated.full_name == "CRUD Updated"
    assert updated.version == 2
    
    await UserService.delete_user(db_session, user.id)
    
    with pytest.raises(HTTPException) as exc:
        await UserService.get_user(db_session, user.id)
    assert exc.value.status_code == 404
"""

for filepath, content in files.items():
    full_path = os.path.join(base_dir, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\\n")

# Update requirements.txt
req_path = os.path.join(base_dir, "backend/requirements.txt")
with open(req_path, "r", encoding="utf-8") as f:
    reqs = f.read()
if "passlib[bcrypt]" not in reqs:
    reqs += "passlib[bcrypt]\\nemail-validator\\n"
with open(req_path, "w", encoding="utf-8") as f:
    f.write(reqs)
