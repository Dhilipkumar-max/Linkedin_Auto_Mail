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
