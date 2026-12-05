import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.routing.adaptive import (
    get_provider_statistics,
    load_adaptive_profiles,
)


client = TestClient(app)

BASE = "/api/v1"

PROMPT = "Design and optimize a distributed system architecture"

STRATEGIES = [
    "economy",
    "performance",
    "speed",
    "balanced",
]


def test_routing_strategies():

    response = client.get(f"{BASE}/routing/strategies")

    assert response.status_code == 200

    data = response.json()

    assert set(data) == set(STRATEGIES)

    for weights in data.values():
        assert sum(weights.values()) == pytest.approx(1.0)


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_routing_recommendation(strategy):

    response = client.post(
        f"{BASE}/routing/recommend",
        json={
            "prompt": PROMPT,
            "strategy": strategy,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["strategy"] == strategy
    assert data["simulated"] is True
    assert len(data["rankings"]) == 3
    assert data["selected_model"] == data["rankings"][0]["model"]


def test_original_generation_preserved():

    response = client.post(
        f"{BASE}/generate",
        json={"prompt": PROMPT},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["routing"]["model"] == "intelliroute-pro"
    assert data["optimization"] is None


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_optimized_generation(strategy):

    response = client.post(
        f"{BASE}/generate",
        json={
            "prompt": PROMPT,
            "strategy": strategy,
        },
    )

    assert response.status_code == 200

    data = response.json()

    optimization = data["optimization"]

    assert optimization["strategy"] == strategy

    assert data["routing"]["model"] == optimization["selected_model"]

    assert data["recovery"]["primary_model"] == optimization["selected_model"]

    assert data["response"]["model"] == data["recovery"]["selected_model"]

    assert data["response"]["simulated"] is True


@pytest.mark.parametrize(
    "endpoint",
    ["/generate", "/routing/recommend"],
)
def test_invalid_strategy(endpoint):

    response = client.post(
        BASE + endpoint,
        json={
            "prompt": PROMPT,
            "strategy": "invalid",
        },
    )

    assert response.status_code == 422


def test_empty_routing_prompt():

    response = client.post(
        f"{BASE}/routing/recommend",
        json={"prompt": "   "},
    )

    assert response.status_code == 422


def test_empty_provider_statistics():

    assert get_provider_statistics() == {}


def test_adaptive_profiles_without_live_data():

    profiles = load_adaptive_profiles()

    assert len(profiles) == 3

    assert all(profile.simulated for profile in profiles)


def test_generation_updates_provider_statistics():

    response = client.post(
        f"{BASE}/generate",
        json={
            "prompt": "What is Python?",
            "strategy": "economy",
        },
    )

    assert response.status_code == 200

    model = response.json()["response"]["model"]

    statistics = get_provider_statistics()

    assert statistics[model]["attempts"] == 1
    assert statistics[model]["successes"] == 1
    assert statistics[model]["reliability"] == 1.0


def test_recommendation_does_not_execute_provider():

    response = client.post(
        f"{BASE}/routing/recommend",
        json={"prompt": PROMPT},
    )

    assert response.status_code == 200
    assert get_provider_statistics() == {}
