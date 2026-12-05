import pytest

from fastapi.testclient import TestClient
from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_models_endpoint():
    response = client.get("/api/v1/models")

    assert response.status_code == 200
    assert len(response.json()["models"]) == 3


def test_generate_endpoint():
    response = client.post(
        "/api/v1/generate",
        json={"prompt": "What is Python?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["routing"]["model"] == "intelliroute-lite"
    assert data["response"]["model"] == "intelliroute-lite"
    assert data["response"]["simulated"] is True


@pytest.mark.parametrize("prompt", ["", "   "])
def test_invalid_prompt(prompt):
    response = client.post(
        "/api/v1/generate",
        json={"prompt": prompt}
    )

    assert response.status_code == 422


def test_missing_prompt():
    response = client.post(
        "/api/v1/generate",
        json={}
    )

    assert response.status_code == 422


def test_oversized_prompt():
    response = client.post(
        "/api/v1/generate",
        json={"prompt": "a" * 20001}
    )

    assert response.status_code == 422
