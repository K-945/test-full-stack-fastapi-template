"""
认证模块 - 集中管理所有认证相关功能

本模块统一管理：
- Token 生成与验证 (TokenHandler)
- 密码哈希与验证 (PasswordManager)
- 认证业务逻辑 (AuthService)

使用方式：
from app.core.auth import auth_service, TokenHandler, password_manager, ALGORITHM
"""

from typing import TYPE_CHECKING

from app.core.auth.token_handler import ALGORITHM, TokenHandler

# 直接导入所需实例
_password_manager = None
_auth_service = None

# 先获取 password_manager
if _password_manager is None:
    from app.core.auth.password_manager import password_manager
    _password_manager = password_manager

# 再获取 auth_service
if _auth_service is None:
    from app.core.auth.auth_service import auth_service
    _auth_service = auth_service

password_manager = _password_manager
auth_service = _auth_service

# 延迟导入类型检查
if TYPE_CHECKING:
    from app.core.auth.auth_service import AuthService
    from app.core.auth.password_manager import PasswordManager


def __getattr__(name: str) -> object:
    """延迟导入实现"""
    if name == "PasswordManager":
        from app.core.auth.password_manager import PasswordManager
        return PasswordManager
    
    if name == "AuthService":
        from app.core.auth.auth_service import AuthService
        return AuthService
    
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "TokenHandler",
    "PasswordManager",
    "AuthService",
    "auth_service",
    "password_manager",
    "ALGORITHM",
]
