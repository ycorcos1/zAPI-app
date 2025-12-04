"""FastAPI middleware for enforcing API key authentication."""

from __future__ import annotations

from typing import Iterable, Sequence

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.status import HTTP_401_UNAUTHORIZED

from app.database import SessionLocal
from app.models.api_key import ApiKey
from app.services.auth import hash_api_key
from app.utils.logging import get_logger

_DEFAULT_EXEMPT_PATHS: Sequence[str] = (
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/docs/oauth2-redirect",
)


class ApiKeyAuthMiddleware(BaseHTTPMiddleware):
    """Middleware that validates Bearer API keys on incoming requests."""

    _logger = get_logger("zapi.auth")

    def __init__(
        self,
        app,
        exempt_paths: Iterable[str] | None = None,
    ) -> None:
        super().__init__(app)
        self._exempt_paths = set(exempt_paths or _DEFAULT_EXEMPT_PATHS)

    async def dispatch(self, request: Request, call_next):
        """Validate the Authorization header before routing the request."""
        if self._should_skip_auth(request):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header:
            self._logger.warning(
                "Authentication failed: missing API key",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "path": request.url.path,
                    "method": request.method,
                    "error_code": "UNAUTHORIZED",
                },
            )
            return self._unauthorized("Missing API key")

        scheme, _, credentials = auth_header.partition(" ")
        if scheme.lower() != "bearer" or not credentials:
            self._logger.warning(
                "Authentication failed: invalid scheme or empty credentials",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "path": request.url.path,
                    "method": request.method,
                    "error_code": "UNAUTHORIZED",
                },
            )
            return self._unauthorized("Invalid API key format")

        key_hash = hash_api_key(credentials)

        session_factory = getattr(request.app.state, "session_factory", SessionLocal)
        session = session_factory() if callable(session_factory) else session_factory
        should_close = getattr(
            request.app.state,
            "session_factory_close",
            session_factory is SessionLocal,
        )
        try:
            api_key = (
                session.query(ApiKey)
                .filter(ApiKey.key_hash == key_hash, ApiKey.active.is_(True))
                .one_or_none()
            )
        finally:
            if should_close and hasattr(session, "close"):
                session.close()

        if api_key is None:
            self._logger.warning(
                "Authentication failed: API key not found or inactive",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "path": request.url.path,
                    "method": request.method,
                    "error_code": "UNAUTHORIZED",
                },
            )
            return self._unauthorized("Invalid API key")

        request.state.api_key_id = str(api_key.id)
        request.state.api_key = api_key

        response = await call_next(request)
        return response

    def _should_skip_auth(self, request: Request) -> bool:
        path = request.url.path.rstrip("/") or "/"
        method = request.method.upper()

        if method == "OPTIONS":
            return True

        return any(
            path == exempt_path or path.startswith(f"{exempt_path}/")
            for exempt_path in self._exempt_paths
        )

    @staticmethod
    def _unauthorized(message: str) -> JSONResponse:
        return JSONResponse(
            status_code=HTTP_401_UNAUTHORIZED,
            content={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": message or "Invalid or missing API key",
                }
            },
        )


