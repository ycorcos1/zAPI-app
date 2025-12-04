from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_500_INTERNAL_SERVER_ERROR

from app.middleware import ApiKeyAuthMiddleware, RequestLoggingMiddleware
from app.routes import events, health, inbox
from app.schemas import ErrorCodes
from app.utils.logging import get_logger

logger = get_logger("zapi")

app = FastAPI(
    title="zAPI",
    description="Zapier Triggers API - Unified event ingestion service",
    version="0.1.0"
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Convert validation errors into standardized error responses."""
    message = "Invalid request payload"
    errors = exc.errors()

    if errors:
        first_error = errors[0]
        error_type = first_error.get("type")
        location = first_error.get("loc", [])
        field = location[-1] if location else "body"

        if error_type == "missing":
            message = f"Field '{field}' is required"
        elif error_type in {"dict_type"}:
            message = f"Field '{field}' must be an object"
        else:
            message = first_error.get("msg", message)

    logger.warning(
        "Validation error",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "method": request.method,
            "path": request.url.path,
            "error_code": ErrorCodes.INVALID_PAYLOAD,
        },
    )

    return JSONResponse(
        status_code=HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "code": ErrorCodes.INVALID_PAYLOAD,
                "message": message,
            }
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all handler for unhandled exceptions."""
    logger.error(
        "Unhandled exception",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "method": request.method,
            "path": request.url.path,
            "error_code": ErrorCodes.INTERNAL_ERROR,
        },
        exc_info=exc,
    )

    response = JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": ErrorCodes.INTERNAL_ERROR,
                "message": "An internal error occurred",
            }
        },
    )

    request_id = getattr(request.state, "request_id", None)
    if request_id:
        response.headers["X-Request-ID"] = request_id

    return response


app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(ApiKeyAuthMiddleware)

app.include_router(health.router)
app.include_router(events.router)
app.include_router(inbox.router)


