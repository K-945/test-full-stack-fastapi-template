from __future__ import annotations

from typing import Any

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ApiResponse(BaseModel):
    code: int
    message: str
    data: Any = None


def create_response(
    code: int = status.HTTP_200_OK,
    message: str = "Success",
    data: Any = None,
) -> dict[str, Any]:
    return {"code": code, "message": message, "data": data}


class UnifiedJSONResponse(JSONResponse):
    media_type = "application/json"

    def __init__(
        self,
        content: Any = None,
        status_code: int = status.HTTP_200_OK,
        message: str = "Success",
        headers: dict[str, str] | None = None,
    ) -> None:
        unified_content = create_response(
            code=status_code, message=message, data=content
        )
        super().__init__(
            content=jsonable_encoder(unified_content),
            status_code=status_code,
            headers=headers,
        )


async def unified_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    if isinstance(exc, RequestValidationError):
        errors = exc.errors()
        error_messages = []
        for error in errors:
            loc = " -> ".join(str(x) for x in error.get("loc", []))
            msg = error.get("msg", "Validation error")
            error_messages.append(f"{loc}: {msg}")
        detail = "; ".join(error_messages)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=create_response(
                code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                message=detail,
                data={"errors": errors},
            ),
        )

    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=create_response(
                code=exc.status_code,
                message=str(exc.detail),
                data=None,
            ),
        )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=create_response(
            code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message="Internal Server Error",
            data=str(exc) if str(exc) else None,
        ),
    )
