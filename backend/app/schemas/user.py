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
