from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from sqlmodel import Session

from app.core.config import settings
from app.core.security import get_password_hash, verify_password
from app.models import TokenPayload, User

ALGORITHM = "HS256"

DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"


class TokenManager:
    _secret_key: str
    _algorithm: str

    def __init__(self, secret_key: str, algorithm: str = ALGORITHM) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm

    def create_access_token(
        self, subject: str | Any, expires_delta: timedelta
    ) -> str:
        expire = datetime.now(timezone.utc) + expires_delta
        to_encode = {"exp": expire, "sub": str(subject)}
        return jwt.encode(to_encode, self._secret_key, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict[str, Any] | None:
        try:
            return jwt.decode(
                token, self._secret_key, algorithms=[self._algorithm]
            )
        except InvalidTokenError:
            return None

    def create_password_reset_token(self, email: str, expire_hours: int) -> str:
        now = datetime.now(timezone.utc)
        expires = now + timedelta(hours=expire_hours)
        to_encode = {
            "exp": expires.timestamp(),
            "nbf": now,
            "sub": email,
        }
        return jwt.encode(to_encode, self._secret_key, algorithm=self._algorithm)

    def verify_password_reset_token(self, token: str) -> str | None:
        try:
            decoded_token = jwt.decode(
                token, self._secret_key, algorithms=[self._algorithm]
            )
            return str(decoded_token["sub"])
        except InvalidTokenError:
            return None


token_manager = TokenManager(secret_key=settings.SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(*, session: Session, email: str, password: str) -> User | None:
    from app.crud import get_user_by_email

    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        verify_password(password, DUMMY_HASH)
        return None
    verified, updated_password_hash = verify_password(password, db_user.hashed_password)
    if not verified:
        return None
    if updated_password_hash:
        db_user.hashed_password = updated_password_hash
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
    return db_user


def decode_access_token(token: str) -> TokenPayload:
    try:
        payload = token_manager.decode_token(token)
        if payload is None:
            raise InvalidTokenError("Invalid token")
        return TokenPayload(**payload)
    except (InvalidTokenError, ValidationError):
        raise ValueError("Could not validate credentials")


def create_access_token(subject: str | Any, expires_delta: timedelta) -> str:
    return token_manager.create_access_token(subject, expires_delta)


def generate_password_reset_token(email: str) -> str:
    return token_manager.create_password_reset_token(
        email, settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS
    )


def verify_password_reset_token(token: str) -> str | None:
    return token_manager.verify_password_reset_token(token)
