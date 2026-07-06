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
