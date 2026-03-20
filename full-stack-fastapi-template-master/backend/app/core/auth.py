"""
Authentication module - Centralized authentication management.

This module consolidates all authentication-related functionality:
- Token creation and verification (access tokens and password reset tokens)
- Password hashing and verification
- User authentication and authorization dependencies
"""

from collections.abc import Generator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher
from pydantic import ValidationError
from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine
from app.models import TokenPayload, User

# Constants
ALGORITHM = "HS256"

# Password hashing configuration
password_hash = PasswordHash(
    (
        Argon2Hasher(),
        BcryptHasher(),
    )
)

# Dummy hash for timing attack prevention when user is not found
DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"

# OAuth2 scheme
reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)


# ============================================================================
# Token Service
# ============================================================================

@dataclass
class TokenData:
    """Token data container."""

    access_token: str
    token_type: str = "bearer"


class TokenService:
    """Service for handling JWT token operations."""

    @staticmethod
    def create_access_token(subject: str | Any, expires_delta: timedelta) -> str:
        """Create a new access token."""
        expire = datetime.now(timezone.utc) + expires_delta
        to_encode = {"exp": expire, "sub": str(subject)}
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    @staticmethod
    def decode_access_token(token: str) -> TokenPayload:
        """Decode and validate an access token."""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
            return TokenPayload(**payload)
        except (InvalidTokenError, ValidationError) as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Could not validate credentials",
            ) from e

    @staticmethod
    def create_password_reset_token(email: str, expires_hours: int) -> str:
        """Create a password reset token."""
        delta = timedelta(hours=expires_hours)
        now = datetime.now(timezone.utc)
        expires = now + delta
        exp = expires.timestamp()
        encoded_jwt = jwt.encode(
            {"exp": exp, "nbf": now, "sub": email},
            settings.SECRET_KEY,
            algorithm=ALGORITHM,
        )
        return encoded_jwt

    @staticmethod
    def verify_password_reset_token(token: str) -> str | None:
        """Verify a password reset token and return the email if valid."""
        try:
            decoded_token = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[ALGORITHM]
            )
            return str(decoded_token["sub"])
        except InvalidTokenError:
            return None


# ============================================================================
# Password Service
# ============================================================================

class PasswordService:
    """Service for handling password operations."""

    @staticmethod
    def hash(password: str) -> str:
        """Hash a password."""
        return password_hash.hash(password)

    @staticmethod
    def verify(plain_password: str, hashed_password: str) -> tuple[bool, str | None]:
        """
        Verify a password against a hash.
        Returns a tuple of (is_valid, updated_hash_if_needed).
        """
        return password_hash.verify_and_update(plain_password, hashed_password)


# ============================================================================
# Database Dependency
# ============================================================================

def get_db() -> Generator[Session, None, None]:
    """Get a database session."""
    with Session(engine) as session:
        yield session


SessionDep = Any  # Will be defined after imports


# ============================================================================
# User Authentication Dependencies
# ============================================================================

TokenDep = Any  # Will be defined after imports


def get_current_user(session: Session, token: str) -> User:
    """
    Get the current user from a token.

    Args:
        session: Database session
        token: JWT access token

    Returns:
        User object

    Raises:
        HTTPException: If token is invalid or user not found/inactive
    """
    token_data = TokenService.decode_access_token(token)
    user = session.get(User, token_data.sub)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return user


def get_current_active_superuser(current_user: User) -> User:
    """
    Check if the current user is a superuser.

    Args:
        current_user: The current authenticated user

    Returns:
        User object if superuser

    Raises:
        HTTPException: If user is not a superuser
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403, detail="The user doesn't have enough privileges"
        )
    return current_user


# ============================================================================
# Backward Compatibility Exports
# ============================================================================

# These exports maintain backward compatibility with existing code
# They delegate to the new service classes

def create_access_token(subject: str | Any, expires_delta: timedelta) -> str:
    """Create a new access token (backward compatible)."""
    return TokenService.create_access_token(subject, expires_delta)


def verify_password(plain_password: str, hashed_password: str) -> tuple[bool, str | None]:
    """Verify a password (backward compatible)."""
    return PasswordService.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password (backward compatible)."""
    return PasswordService.hash(password)


def generate_password_reset_token(email: str) -> str:
    """Generate a password reset token (backward compatible)."""
    return TokenService.create_password_reset_token(
        email, settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS
    )


def verify_password_reset_token(token: str) -> str | None:
    """Verify a password reset token (backward compatible)."""
    return TokenService.verify_password_reset_token(token)
