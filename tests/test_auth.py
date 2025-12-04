"""Tests for the API key authentication layer."""

from __future__ import annotations

from fastapi import Request

from app.main import app


@app.get("/auth-check")
def auth_check(request: Request):
    """Utility route used only for authentication tests."""
    return {"api_key_id": request.state.api_key_id}


class TestApiKeyAuthMiddleware:
    """Validate middleware behavior for API key enforcement."""

    def test_missing_auth_header_returns_401(self, client):
        response = client.get("/auth-check")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_invalid_auth_scheme_returns_401(self, client):
        response = client.get(
            "/auth-check", headers={"Authorization": "Basic abc123"}
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_unknown_api_key_returns_401(self, client):
        response = client.get(
            "/auth-check", headers={"Authorization": "Bearer not-a-real-key"}
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_inactive_api_key_returns_401(self, client, api_key_factory):
        raw_key, api_key = api_key_factory(active=False)
        assert api_key.active is False

        response = client.get(
            "/auth-check", headers={"Authorization": f"Bearer {raw_key}"}
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_valid_api_key_allows_request(self, client, auth_headers):
        response = client.get("/auth-check", headers=auth_headers)
        assert response.status_code == 200
        assert "api_key_id" in response.json()

    def test_health_endpoint_remains_public(self, client):
        response = client.get("/health")
        assert response.status_code == 200

