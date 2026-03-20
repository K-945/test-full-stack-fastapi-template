from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.models import ResponseModel


def create_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            content=ResponseModel(
                code=exc.status_code,
                message="error",
                data={"detail": exc.detail} if isinstance(exc.detail, str) else exc.detail
            ).model_dump(),
            status_code=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            content=ResponseModel(
                code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                message="validation error",
                data={"errors": exc.errors(), "body": exc.body}
            ).model_dump(),
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )