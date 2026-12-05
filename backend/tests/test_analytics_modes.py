import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings


client = TestClient(app)


@pytest.mark.parametrize(
    "mode",
    ["simulated", "real", "all"],
)
def test_analytics_mode_filter(mode):
    response = client.get(
        "/api/v1/monitoring/analytics",
        params={"mode": mode},
    )

    assert response.status_code == 200
    assert response.json()["analytics_mode"] == mode


def test_current_mock_analytics(monkeypatch):
    monkeypatch.setattr(settings, "provider_mode", "mock")

    response = client.get("/api/v1/monitoring/analytics")

    assert response.status_code == 200
    assert response.json()["analytics_mode"] == "simulated"


def test_current_real_analytics(monkeypatch):
    monkeypatch.setattr(settings, "provider_mode", "ollama")

    response = client.get("/api/v1/monitoring/analytics")

    assert response.status_code == 200
    assert response.json()["analytics_mode"] == "real"


def test_invalid_analytics_mode():
    response = client.get(
        "/api/v1/monitoring/analytics?mode=invalid"
    )

    assert response.status_code == 422
