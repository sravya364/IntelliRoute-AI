import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.providers.mock import PROVIDERS


client = TestClient(app)


def test_empty_analytics():
    response = client.get("/api/v1/monitoring/analytics")

    assert response.status_code == 200

    data = response.json()

    assert data["total_requests"] == 0
    assert data["total_cost_usd"] == 0
    assert data["total_tokens"] == 0


def test_request_is_logged():
    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"}
    )

    assert response.status_code == 200

    request_id = response.json()["request_id"]

    logs = client.get(
        "/api/v1/monitoring/logs"
    ).json()

    assert logs["count"] == 1
    assert logs["logs"][0]["request_id"] == request_id
    assert logs["logs"][0]["status"] == "success"


def test_analytics_after_generation():
    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"}
    )

    assert response.status_code == 200

    data = client.get(
        "/api/v1/monitoring/analytics"
    ).json()

    assert data["total_requests"] == 1
    assert data["successful_requests"] == 1
    assert data["failed_requests"] == 0
    assert data["success_rate"] == 100
    assert data["total_cost_usd"] > 0
    assert data["total_tokens"] > 0


def test_invalid_log_limit():
    response = client.get(
        "/api/v1/monitoring/logs?limit=0"
    )

    assert response.status_code == 422


def test_provider_failure_is_logged(monkeypatch):
    async def failing_generate(prompt):
        raise RuntimeError("Simulated provider failure")

    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        failing_generate
    )

    failure_client = TestClient(
        app,
        raise_server_exceptions=False
    )

    response = failure_client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"}
    )

    assert response.status_code == 500

    logs = client.get(
        "/api/v1/monitoring/logs"
    ).json()

    assert logs["count"] == 1
    assert logs["logs"][0]["status"] == "failed"
    assert logs["logs"][0]["error"] == "RuntimeError"

    analytics = client.get(
        "/api/v1/monitoring/analytics"
    ).json()

    assert analytics["failed_requests"] == 1
    assert analytics["success_rate"] == 0
