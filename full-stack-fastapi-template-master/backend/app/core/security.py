"""
安全模块 - 向后兼容层

注意：新代码应直接使用 app.core.auth 模块
本文件保留用于向后兼容性
"""

from datetime import timedelta
from typing import Any, Tuple, Union

from app.core.auth.auth_service import auth_service
from app.core.auth.password_manager import PasswordManager, password_manager
from app.core.auth.token_handler import ALGORITHM

# 为了向后兼容 - 创建一个兼容的 wrapper
class _PasswordHashWrapper:
    def __init__(self, manager):
        self._manager = manager
    
    def hash(self, password):
        return self._manager.hash(password)
    
    def verify_and_update(self, plain_password, hashed_password):
        return self._manager.verify_and_update(plain_password, hashed_password)
    
    def verify(self, plain_password, hashed_password):
        result, _ = self._manager.verify_and_update(plain_password, hashed_password)
        return result


# 为了向后兼容重新导出
password_hash = _PasswordHashWrapper(password_manager)


def create_access_token(subject: Union[str, Any], expires_delta: timedelta) -> str:
    """创建访问令牌 - 向后兼容"""
    return auth_service.token_handler.create_access_token(
        subject, expires_delta
    )


def verify_password(
    plain_password: str, hashed_password: str
) -> Tuple[bool, Any]:
    """验证密码 - 向后兼容"""
    return auth_service.verify_password(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希 - 向后兼容"""
    return auth_service.get_password_hash(password)
