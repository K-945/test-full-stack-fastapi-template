import json
from typing import Any, Awaitable, Callable

import sentry_sdk
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response as StarletteResponse

from app.api.main import api_router
from app.core.config import settings
from app.core.response import create_response


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
)

if settings.all_cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def unified_response_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)

    if request.url.path.startswith(f"{settings.API_V1_STR}/docs"):
        return response
    if request.url.path.startswith(f"{settings.API_V1_STR}/openapi.json"):
        return response
    if request.url.path == "/health":
        return response

    if isinstance(response, StarletteResponse):
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk

        try:
            original_data = json.loads(response_body.decode())

            if isinstance(original_data, dict) and all(
                key in original_data for key in ["code", "message", "data"]
            ):
                return JSONResponse(
                    content=original_data,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                )

            if response.status_code >= 400:
                if "detail" in original_data:
                    message = original_data["detail"]
                    data = None
                else:
                    message = "Error"
                    data = original_data
                unified_data = create_response(
                    code=response.status_code, message=message, data=data
                )
            else:
                unified_data = create_response(
                    code=response.status_code, message="Success", data=original_data
                )

            return JSONResponse(
                content=jsonable_encoder(unified_data),
                status_code=response.status_code,
                headers=dict(response.headers),
            )
        except json.JSONDecodeError:
            return Response(
                content=response_body,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )

    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> Response:
    return JSONResponse(
        status_code=exc.status_code,
        content=create_response(
            code=exc.status_code,
            message=str(exc.detail),
            data=None,
        ),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> Response:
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


app.include_router(api_router, prefix=settings.API_V1_STR)
