"""Tests for logging middleware, error handling, and formatting."""

from __future__ import annotations

import json
import logging
import uuid

from fastapi.testclient import TestClient

from app.schemas import ErrorCodes
from app.utils.logging import JSONFormatter


def test_json_formatter_outputs_expected_fields() -> None:
    """Ensure JSONFormatter produces JSON with core fields."""
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="zapi.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=0,
        msg="Test message",
        args=(),
        exc_info=None,
    )
    record.request_id = "1234"
    record.method = "GET"
    record.path = "/health"
    record.status_code = 200
    record.latency_ms = 12.34

    rendered = formatter.format(record)
    payload = json.loads(rendered)

    assert payload["logger"] == "zapi.test"
    assert payload["level"] == "INFO"
    assert payload["message"] == "Test message"
    assert payload["request_id"] == "1234"
    assert payload["method"] == "GET"
    assert payload["path"] == "/health"
    assert payload["status_code"] == 200
    assert payload["latency_ms"] == 12.34
    assert "timestamp" in payload


def test_request_logging_adds_request_id_header(client: TestClient) -> None:
    """Every response should include an X-Request-ID header."""
    response = client.get("/health")
    assert response.status_code == 200
    request_id = response.headers.get("X-Request-ID")
    assert request_id is not None
    assert len(request_id) == 36  # UUID format


def test_error_response_format_unauthorized(client: TestClient) -> None:
    """401 responses should use the standardized error envelope."""
    response = client.get("/inbox")
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == ErrorCodes.UNAUTHORIZED
    assert "message" in data["error"]


def test_error_response_format_invalid_payload(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    """400 validation errors should use standardized response schema."""
    response = client.post("/events", json={"unexpected": "value"}, headers=auth_headers)
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == ErrorCodes.INVALID_PAYLOAD
    assert "message" in data["error"]


def test_error_response_format_not_found(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    """404 responses should use standardized response schema."""
    response = client.post(
        f"/events/{uuid.uuid4()}/ack",
        headers=auth_headers,
    )
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == ErrorCodes.NOT_FOUND


def test_error_response_hides_sensitive_information(client: TestClient) -> None:
    """Sensitive data such as API keys should never appear in responses."""
    secret_key = "secret_key_12345"
    response = client.get(
        "/inbox",
        headers={"Authorization": f"Bearer {secret_key}"},
    )
    assert response.status_code == 401
    assert secret_key not in response.text

