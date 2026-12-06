import httpx
import pytest

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings


client = TestClient(app)


@pytest.fixture
def ollama_mode(monkeypatch):
    monkeypatch.setattr(settings, "provider_mode", "ollama")


def ollama_response():
    return httpx.Response(
        200,
        json={
            "response": "Docker provides containerization.",
            "done": True,
            "prompt_eval_count": 10,
            "eval_count": 8,
        },
        request=httpx.Request(
            "POST",
            "http://127.0.0.1:11434/api/generate",
        ),
    )


def test_ollama_model_listing(ollama_mode):
    response = client.get("/api/v1/models")

    assert response.status_code == 200
    assert response.json()["mode"] == "ollama"
    assert len(response.json()["models"]) == 3


def test_ollama_generation_pipeline(ollama_mode, monkeypatch):

    def missing_profiles(*args, **kwargs):
        raise FileNotFoundError("Real benchmark unavailable")

    monkeypatch.setattr(
        "backend.app.routing.decision.load_adaptive_profiles",
        missing_profiles,
    )

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
    ) as post:

        post.return_value = ollama_response()

        response = client.post(
            "/api/v1/generate",
            json={
                "prompt": "Explain Docker",
                "strategy": "balanced",
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["response"]["simulated"] is False
    assert data["response"]["input_tokens"] == 10
    assert data["response"]["output_tokens"] == 8
    assert data["optimization"]["rankings"] == []
    assert data["optimization"]["selection_score"] is None

    logs = client.get(
        "/api/v1/monitoring/logs?mode=real"
    ).json()

    assert logs["count"] == 1
    assert logs["logs"][0]["simulated"] is False

    mock_logs = client.get(
        "/api/v1/monitoring/logs?mode=simulated"
    ).json()

    assert mock_logs["count"] == 0


def test_ollama_provider_failover(ollama_mode):

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
    ) as post:

        post.side_effect = [
            httpx.ReadTimeout("Provider timeout"),
            ollama_response(),
        ]

        response = client.post(
            "/api/v1/generate",
            json={"prompt": "Hello"},
        )

    assert response.status_code == 200

    data = response.json()

    assert data["recovery"]["fallback_used"] is True
    assert data["recovery"]["attempt_count"] == 2
    assert data["recovery"]["attempts"][0]["status"] == "timeout"
    assert data["response"]["simulated"] is False


def test_all_ollama_providers_fail(ollama_mode):

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
    ) as post:

        post.side_effect = httpx.ConnectError(
            "Ollama unavailable"
        )

        response = client.post(
            "/api/v1/generate",
            json={"prompt": "Hello"},
        )

    assert response.status_code == 503

    logs = client.get(
        "/api/v1/monitoring/logs?mode=real"
    ).json()

    assert logs["count"] == 1
    assert logs["logs"][0]["status"] == "failed"
    assert logs["logs"][0]["simulated"] is False
    assert logs["logs"][0]["attempt_count"] == 3


def test_real_benchmark_driven_routing(ollama_mode, monkeypatch):

    from backend.app.routing.optimizer import ModelProfile

    def real_profiles(task_type=None, mode="simulated"):
        assert mode == "real"

        return [
            ModelProfile(
                model="intelliroute-lite",
                quality=0.40,
                cost_usd=0.0,
                latency_ms=3000.0,
                reliability=1.0,
                simulated=False,
            ),
            ModelProfile(
                model="intelliroute-balanced",
                quality=0.90,
                cost_usd=0.0,
                latency_ms=6000.0,
                reliability=1.0,
                simulated=False,
            ),
        ]

    monkeypatch.setattr(
        "backend.app.routing.decision.load_adaptive_profiles",
        real_profiles,
    )

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
    ) as post:

        post.return_value = ollama_response()

        response = client.post(
            "/api/v1/generate",
            json={
                "prompt": "Explain Docker",
                "strategy": "performance",
            },
        )

    assert response.status_code == 200

    data = response.json()
    optimization = data["optimization"]

    assert optimization["simulated"] is False
    assert len(optimization["rankings"]) == 2
    assert optimization["selection_score"] is not None
    assert optimization["selected_model"] == "intelliroute-balanced"
    assert data["response"]["model"] == "intelliroute-balanced"
    assert data["response"]["simulated"] is False

def test_disabled_provider_skipped(ollama_mode, monkeypatch):

    monkeypatch.setattr(
        settings,
        "ollama_enabled_models",
        "intelliroute-lite,intelliroute-balanced",
    )

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
    ) as post:

        post.side_effect = [
            httpx.ReadTimeout("Provider timeout"),
            ollama_response(),
        ]

        response = client.post(
            "/api/v1/generate",
            json={"prompt": "Explain Docker"},
        )

    assert response.status_code == 200

    recovery = response.json()["recovery"]

    assert recovery["fallback_used"] is True
    assert recovery["attempt_count"] == 2

    assert [
        attempt["model"]
        for attempt in recovery["attempts"]
    ] == [
        "intelliroute-balanced",
        "intelliroute-lite",
    ]
