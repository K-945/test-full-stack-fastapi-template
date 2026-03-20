from __future__ import annotations

from typing import Any, Generic, TypeVar

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

T = TypeVar("T")


class StandardResponse(BaseModel, Generic[T]):
    code: int = 200
    message: str = "success"
    data: T | None = None


class ErrorResponse(BaseModel):
    code: int
    message: str
    data: None = None


def create_success_response(data: Any, message: str = "success") -> dict[str, Any]:
    return {
        "code": 200,
        "message": message,
        "data": data
    }


def create_error_response(code: int, message: str) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "data": None
    }
