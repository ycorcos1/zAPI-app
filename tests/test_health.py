def test_health_endpoint_returns_200(client):
    """Test that /health endpoint returns 200 OK."""
    response = client.get("/health")
    assert response.status_code == 200


def test_health_endpoint_returns_status(client):
    """Test that /health returns expected status fields."""
    response = client.get("/health")
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"
    assert "database" in data

