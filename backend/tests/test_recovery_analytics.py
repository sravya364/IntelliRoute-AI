from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.providers.mock import PROVIDERS

client = TestClient(app)


def get_recovery():
    response = client.get("/api/v1/monitoring/analytics")
    assert response.status_code == 200
    return response.json()["recovery"]


def generate():
    return client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"},
    )


def test_empty_recovery_analytics():
    data = get_recovery()

    assert data["tracked_requests"] == 0
    assert data["fallback_requests"] == 0
    assert data["recovered_requests"] == 0
    assert data["total_provider_attempts"] == 0
    assert data["recovery_rate"] == 0.0


def test_normal_request_analytics():
    assert generate().status_code == 200

    data = get_recovery()

    assert data["tracked_requests"] == 1
    assert data["fallback_requests"] == 0
    assert data["total_provider_attempts"] == 1
    assert data["provider_failures"] == 0


def test_successful_fallback_analytics(monkeypatch):
    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        AsyncMock(side_effect=RuntimeError("Provider failed")),
    )

    assert generate().status_code == 200

    data = get_recovery()

    assert data["tracked_requests"] == 1
    assert data["fallback_requests"] == 1
    assert data["recovered_requests"] == 1
    assert data["unrecoverable_requests"] == 0
    assert data["provider_failures"] == 1
    assert data["total_provider_attempts"] == 2
    assert data["recovery_rate"] == 100.0
    assert data["average_recovery_latency_ms"] > 0


def test_unrecoverable_request_analytics(monkeypatch):
    for provider in PROVIDERS.values():
        monkeypatch.setattr(
            provider,
            "generate",
            AsyncMock(side_effect=RuntimeError("Provider failed")),
        )

    assert generate().status_code == 503

    data = get_recovery()

    assert data["tracked_requests"] == 1
    assert data["fallback_requests"] == 1
    assert data["recovered_requests"] == 0
    assert data["unrecoverable_requests"] == 1
    assert data["provider_failures"] == 3
    assert data["total_provider_attempts"] == 3
    assert data["recovery_rate"] == 0.0


def test_provider_timeout_analytics(monkeypatch):
    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        AsyncMock(side_effect=TimeoutError("Provider timeout")),
    )

    assert generate().status_code == 200

    data = get_recovery()

    assert data["provider_timeouts"] == 1
    assert data["provider_failures"] == 0
    assert data["recovered_requests"] == 1
    assert data["total_provider_attempts"] == 2
