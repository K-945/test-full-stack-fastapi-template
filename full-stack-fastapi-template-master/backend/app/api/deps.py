"""
API Dependencies module.

This module contains FastAPI dependencies for authentication and database access.
All authentication logic is delegated to the centralized auth module.
"""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.core.auth import (
    TokenService,
    get_current_active_superuser as _get_current_active_superuser,
    get_current_user as _get_current_user,
    get_db as _get_db,
)
from app.core.config import settings
from app.core.db import engine
from app.models import User

# OAuth2 scheme for token authentication
reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)


# ============================================================================
# Database Dependency
# ============================================================================

def get_db() -> Generator[Session, None, None]:
    """Get a database session."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]


# ============================================================================
# Token Dependency
# ============================================================================

TokenDep = Annotated[str, Depends(reusable_oauth2)]


# ============================================================================
# User Dependencies
# ============================================================================

def get_current_user(session: SessionDep, token: TokenDep) -> User:
    """
    Dependency to get the current authenticated user.

    Args:
        session: Database session
        token: JWT access token from request

    Returns:
        User: The authenticated user

    Raises:
        HTTPException: If authentication fails
    """
    return _get_current_user(session, token)


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_active_superuser(current_user: CurrentUser) -> User:
    """
    Dependency to check if the current user is a superuser.

    Args:
        current_user: The current authenticated user

    Returns:
        User: The superuser

    Raises:
        HTTPException: If user is not a superuser
    """
    return _get_current_active_superuser(current_user)


# Re-export TokenService for convenience
__all__ = [
    "reusable_oauth2",
    "get_db",
    "SessionDep",
    "TokenDep",
    "get_current_user",
    "CurrentUser",
    "get_current_active_superuser",
    "TokenService",
]
