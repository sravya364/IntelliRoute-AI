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



def test_provider_failure_is_recovered(monkeypatch):
    async def failing_generate(prompt):
        raise RuntimeError("Simulated provider failure")

    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        failing_generate,
    )

    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"},
    )

    assert response.status_code == 200

    data = response.json()
    recovery = data["recovery"]

    assert recovery["fallback_used"] is True
    assert recovery["primary_model"] == "intelliroute-lite"
    assert recovery["selected_model"] == "intelliroute-balanced"
    assert recovery["attempt_count"] == 2

    logs = client.get("/api/v1/monitoring/logs").json()
    record = logs["logs"][0]

    assert record["request_id"] == data["request_id"]
    assert record["status"] == "success"
    assert record["fallback_used"] is True
    assert record["attempt_count"] == 2
    assert record["attempts"][0]["status"] == "failed"
    assert record["attempts"][1]["status"] == "success"

    analytics = client.get(
        "/api/v1/monitoring/analytics"
    ).json()

    assert analytics["successful_requests"] == 1
    assert analytics["failed_requests"] == 0


def test_all_provider_failures_are_logged(monkeypatch):
    async def failing_generate(prompt):
        raise RuntimeError("Simulated provider failure")

    for provider in PROVIDERS.values():
        monkeypatch.setattr(
            provider,
            "generate",
            failing_generate,
        )

    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"},
    )

    assert response.status_code == 503

    logs = client.get("/api/v1/monitoring/logs").json()

    assert logs["count"] == 1

    record = logs["logs"][0]

    assert record["status"] == "failed"
    assert record["error"] == "AllProvidersFailedError"
    assert record["attempt_count"] == 3
    assert record["fallback_used"] is True

    assert all(
        attempt["status"] == "failed"
        for attempt in record["attempts"]
    )

    analytics = client.get(
        "/api/v1/monitoring/analytics"
    ).json()

    assert analytics["failed_requests"] == 1
    assert analytics["success_rate"] == 0


def test_normal_request_recovery_metadata():
    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"},
    )

    assert response.status_code == 200

    recovery = response.json()["recovery"]

    assert recovery["fallback_used"] is False
    assert recovery["attempt_count"] == 1
    assert recovery["attempts"][0]["status"] == "success"

    logs = client.get("/api/v1/monitoring/logs").json()

    assert logs["logs"][0]["fallback_used"] is False
    assert logs["logs"][0]["attempt_count"] == 1
