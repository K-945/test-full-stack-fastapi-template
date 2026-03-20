import json
from typing import Any, Union

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.models import ResponseModel


class UnifiedResponseMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Handle 404 errors specially (they return HTML by default)
        if response.status_code == 404:
            wrapped_response = ResponseModel(
                code=404,
                message="error",
                data={"detail": "Not Found"}
            )
            return JSONResponse(
                content=wrapped_response.model_dump(),
                status_code=404
            )

        # For error responses with empty content, we need to wrap them
        if response.status_code >= 400:
            # Try to read response body to see if there's any content
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk
            
            if not response_body or response_body == b"":
                # Empty error response - create generic error response
                wrapped_response = ResponseModel(
                    code=response.status_code,
                    message="error",
                    data={"detail": "An error occurred"}
                )
                return JSONResponse(
                    content=wrapped_response.model_dump(),
                    status_code=response.status_code
                )
            
            # Try to parse existing JSON error
            try:
                data = json.loads(response_body.decode("utf-8"))
                if isinstance(data, dict) and {"code", "message", "data"}.issubset(data.keys()):
                    return JSONResponse(content=data, status_code=response.status_code)
                
                # Wrap existing error data
                wrapped_response = ResponseModel(
                    code=response.status_code,
                    message="error",
                    data=data
                )
                return JSONResponse(
                    content=wrapped_response.model_dump(),
                    status_code=response.status_code
                )
            except json.JSONDecodeError:
                # Couldn't parse - create generic error
                wrapped_response = ResponseModel(
                    code=response.status_code,
                    message="error",
                    data=None
                )
                return JSONResponse(
                    content=wrapped_response.model_dump(),
                    status_code=response.status_code
                )

        # For successful responses
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return response

        # Read response body
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk

        # Try to parse and wrap successful responses
        try:
            data = json.loads(response_body.decode("utf-8"))
            # Check if already wrapped
            if isinstance(data, dict) and {"code", "message", "data"}.issubset(data.keys()):
                return response

            # Wrap the successful response
            wrapped_response = ResponseModel(
                code=response.status_code,
                message="success",
                data=data
            )
            return JSONResponse(
                content=wrapped_response.model_dump(),
                status_code=response.status_code,
                headers=dict(response.headers)
            )
        except json.JSONDecodeError:
            # Invalid JSON but successful status code - return as-is
            return response