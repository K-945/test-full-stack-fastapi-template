from datetime import timedelta
from typing import Any, Optional, Tuple, Union
from uuid import UUID

from sqlmodel import Session

from app.core.auth.token_handler import TokenHandler
from app.core.config import settings
from app.models import Token, User


class AuthService:
    """
    认证服务类，统一管理所有认证相关操作
    """

    def __init__(
        self,
        token_handler: Optional[TokenHandler] = None,
    ):
        self.token_handler = token_handler or TokenHandler()
        # 延迟初始化 password_manager 以避免导入问题
        self._password_manager = None

    @property
    def password_manager(self):
        if self._password_manager is None:
            from app.core.auth.password_manager import password_manager
            self._password_manager = password_manager
        return self._password_manager

    def authenticate_user(
        self, session: Session, email: str, password: str
    ) -> Optional[User]:
        """
        验证用户凭据
        """
        # 延迟导入避免循环依赖
        from app import crud
        return crud.authenticate(
            session=session, email=email, password=password
        )

    def create_access_token_for_user(self, user_id: Union[UUID, str, Any]) -> Token:
        """
        为用户创建访问令牌
        """
        access_token_expires = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        return Token(
            access_token=self.token_handler.create_access_token(
                str(user_id), expires_delta=access_token_expires
            )
        )

    def create_password_reset_token(self, email: str) -> str:
        """
        创建密码重置令牌
        """
        return self.token_handler.create_password_reset_token(email=email)

    def verify_password_reset_token(self, token: str) -> Optional[str]:
        """
        验证密码重置令牌
        """
        return self.token_handler.verify_password_reset_token(token=token)

    def get_password_hash(self, password: str) -> str:
        """
        获取密码哈希
        """
        return self.password_manager.hash(password)

    def verify_password(
        self, plain_password: str, hashed_password: str
    ) -> Tuple[bool, Optional[str]]:
        """
        验证密码
        """
        return self.password_manager.verify_and_update(
            plain_password, hashed_password
        )


# 全局实例
auth_service = AuthService()
