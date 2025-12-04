"""Standardized error response schemas."""

from __future__ import annotations

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Inner error detail structure."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Standardized error response envelope."""

    error: ErrorDetail


class ErrorCodes:
    """Known error codes returned by the API."""

    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_PAYLOAD = "INVALID_PAYLOAD"
    NOT_FOUND = "NOT_FOUND"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    INVALID_CURSOR = "INVALID_CURSOR"


