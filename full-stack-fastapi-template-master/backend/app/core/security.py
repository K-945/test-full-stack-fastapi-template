"""
Security module - Backward compatibility wrapper for auth module.

This module re-exports authentication functionality from the centralized auth module.
New code should import from app.core.auth directly.
"""

# Re-export all authentication functionality from the centralized auth module
# This maintains backward compatibility with existing imports

from app.core.auth import (
    ALGORITHM,
    DUMMY_HASH,
    PasswordService,
    TokenService,
    create_access_token,
    get_password_hash,
    password_hash,
    verify_password,
)

__all__ = [
    "ALGORITHM",
    "DUMMY_HASH",
    "PasswordService",
    "TokenService",
    "create_access_token",
    "get_password_hash",
    "password_hash",
    "verify_password",
]
