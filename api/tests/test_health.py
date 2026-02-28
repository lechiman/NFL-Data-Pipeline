"""Tests for health check endpoint."""
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_check() -> None:
    """Test health check endpoint returns 200."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "sports-analytics-api"
    assert "timestamp" in data


def test_root_endpoint() -> None:
    """Test root endpoint returns welcome message."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "docs" in data

