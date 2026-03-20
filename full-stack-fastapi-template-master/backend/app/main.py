from __future__ import annotations

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from app.api.main import api_router
from app.core.config import settings


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
)

# Set all CORS enabled origins
if settings.all_cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    message = "Validation error"
    if errors:
        first_error = errors[0]
        field = ".".join(str(x) for x in first_error.get("loc", []))
        message = f"{field}: {first_error.get('msg', 'Validation error')}"
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": message,
            "data": None
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if hasattr(exc, "status_code"):
        status_code = exc.status_code
        detail = getattr(exc, "detail", str(exc))
    else:
        status_code = 500
        detail = "Internal server error"
    return JSONResponse(
        status_code=status_code,
        content={
            "code": status_code,
            "message": detail,
            "data": None
        }
    )


@app.middleware("http")
async def standardize_response(request: Request, call_next):
    response = await call_next(request)

    # Skip non-JSON responses (like HTML responses)
    content_type = response.headers.get("content-type", "")
    if "application/json" not in content_type:
        return response

    # Read the original response body
    from starlette.responses import StreamingResponse
    if isinstance(response, StreamingResponse):
        return response

    # Get response body
    response_body = b""
    async for chunk in response.body_iterator:
        response_body += chunk

    # Parse and wrap the response
    import json
    try:
        original_data = json.loads(response_body)
    except:
        original_data = None

    # If already in standard format, skip
    if isinstance(original_data, dict) and "code" in original_data and "message" in original_data and "data" in original_data:
        return JSONResponse(
            content=original_data,
            status_code=response.status_code,
            headers=dict(response.headers)
        )

    # Create standardized response
    status_code = response.status_code
    if 200 <= status_code < 300:
        standardized_body = {
            "code": 200,
            "message": "success",
            "data": original_data
        }
    else:
        # For error responses not caught by exception handlers
        if isinstance(original_data, dict) and "detail" in original_data:
            message = original_data["detail"]
        else:
            message = str(original_data) if original_data else "Error"
        standardized_body = {
            "code": status_code,
            "message": message,
            "data": None
        }

    return JSONResponse(
        content=standardized_body,
        status_code=200 if 200 <= status_code < 300 else status_code,
        headers=dict(response.headers)
    )


app.include_router(api_router, prefix=settings.API_V1_STR)
