from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import Annotated, Union, Optional

from app.utils.database import DbSession, get_db
from app.models.user import User, UserRole
from app.features.auth.service import get_current_user, get_current_user_from_cookie

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def get_current_user_dependency(
    request: Request,
    db: DbSession,
    token: Optional[str] = Depends(oauth2_scheme)
) -> User:
    """Get current authenticated user"""
    if token:
        return get_current_user(token, db)
    return get_current_user_from_cookie(request, db)


def get_current_user_optional(
    request: Request,
    db: DbSession,
    token: Optional[str] = Depends(oauth2_scheme)
) -> Optional[User]:
    """Get current user or None if authentication fails"""
    try:
        if token:
            return get_current_user(token, db)
        return get_current_user_from_cookie(request, db)
    except HTTPException:
        # Return None if authentication fails instead of raising exception
        return None


def get_current_admin_user(current_user: User = Depends(get_current_user_dependency)) -> User:
    """Get current user and validate admin role"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


def get_current_sponsor_user(current_user: User = Depends(get_current_user_dependency)) -> User:
    """Get current user and validate sponsor role"""
    if current_user.role != UserRole.SPONSOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sponsor access required"
        )
    return current_user


def get_current_sponsor_or_admin_user(current_user: User = Depends(get_current_user_dependency)) -> User:
    """Get current user and validate sponsor or admin role"""
    if current_user.role not in [UserRole.ADMIN, UserRole.SPONSOR]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or sponsor access required"
        )
    return current_user


# Type aliases for convenience
CurrentUser = Annotated[User, Depends(get_current_user_dependency)]
OptionalCurrentUser = Annotated[Optional[User], Depends(get_current_user_optional)]
AdminUser = Annotated[User, Depends(get_current_admin_user)]
AdminOrSponsorUser = Annotated[User, Depends(get_current_sponsor_or_admin_user)]