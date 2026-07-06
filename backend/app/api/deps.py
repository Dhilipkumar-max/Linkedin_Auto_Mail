from fastapi import Depends, Header, HTTPException, status

from app.models.user import User, UserRole


async def get_current_user(x_user_role: str = Header(default="ADMIN")) -> User:
    """
    Mock Dependency. Since JWT was not implemented in prior phases,
    this returns a mocked user based on the X-User-Role header for RBAC testing.
    """
    try:
        role = UserRole(x_user_role.upper())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid role provided in header",
        )

    # Create a mock un-persisted User object
    user = User(
        email="mock@internwatch.ai", full_name="Mock User", role=role, is_active=True
    )
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required"
        )
    return current_user


async def require_placement_officer(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role not in [UserRole.ADMIN, UserRole.PLACEMENT_OFFICER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Placement Officer privileges required",
        )
    return current_user
