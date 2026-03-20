from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union

import jwt
from jwt.exceptions import InvalidTokenError

from app.core.config import settings

ALGORITHM = "HS256"


class TokenHandler:
    """
    抽象 Token 处理类，统一管理所有 token 相关操作
    """

    @staticmethod
    def create_access_token(subject: Union[str, Any], expires_delta: timedelta) -> str:
        """创建访问令牌"""
        expire = datetime.now(timezone.utc) + expires_delta
        to_encode = {"exp": expire, "sub": str(subject)}
        encoded_jwt = jwt.encode(
            to_encode, settings.SECRET_KEY, algorithm=ALGORITHM
        )
        return encoded_jwt

    @staticmethod
    def create_password_reset_token(email: str) -> str:
        """创建密码重置令牌"""
        delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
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
    def verify_token(token: str) -> Optional[Dict[str, Any]]:
        """验证 token 并返回 payload"""
        try:
            decoded_token = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[ALGORITHM]
            )
            return decoded_token
        except InvalidTokenError:
            return None

    @staticmethod
    def verify_access_token(token: str) -> Optional[str]:
        """验证访问令牌并返回 subject"""
        payload = TokenHandler.verify_token(token)
        if payload and "sub" in payload:
            return str(payload["sub"])
        return None

    @staticmethod
    def verify_password_reset_token(token: str) -> Optional[str]:
        """验证密码重置令牌并返回 email"""
        payload = TokenHandler.verify_token(token)
        if payload and "sub" in payload:
            return str(payload["sub"])
        return None
