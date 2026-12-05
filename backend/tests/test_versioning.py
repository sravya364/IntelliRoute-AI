import pytest

from fastapi.testclient import TestClient
from backend.app.main import app


client = TestClient(app)

BASE = "/api/v1/versioning"
MODEL = "intelliroute-lite"


def register(version):

    return client.post(
        f"{BASE}/register",
        json={"model": MODEL, "version": version},
    )


def evaluate(version, quality=0.90, reliability=0.99, latency=250):

    return client.post(
        f"{BASE}/evaluate",
        json={
            "model": MODEL,
            "version": version,
            "quality": quality,
            "reliability": reliability,
            "latency_ms": latency,
        },
    )


def activate(version):

    return client.post(
        f"{BASE}/activate",
        json={"model": MODEL, "version": version},
    )


def prepare_version(version):

    assert register(version).status_code == 201
    assert evaluate(version).status_code == 200
    assert activate(version).status_code == 200


def active_version():

    return client.get(
        f"{BASE}/models/{MODEL}/active"
    ).json()["active_version"]


def observe(version, quality=0.90, reliability=0.99, latency=250):

    return client.post(
        f"{BASE}/check-degradation",
        json={
            "model": MODEL,
            "version": version,
            "quality": quality,
            "reliability": reliability,
            "latency_ms": latency,
        },
    )


def test_thresholds():

    response = client.get(f"{BASE}/thresholds")

    assert response.status_code == 200
    assert response.json()["minimum_quality"] == 0.70


def test_register_candidate():

    response = register("v1")

    assert response.status_code == 201
    assert response.json()["status"] == "candidate"


def test_duplicate_registration():

    register("v1")

    assert register("v1").status_code == 409


def test_approved_version():

    register("v1")

    assert evaluate("v1").json()["status"] == "approved"


@pytest.mark.parametrize(
    "quality,reliability,latency",
    [
        (0.40, 0.99, 250),
        (0.90, 0.80, 250),
        (0.90, 0.99, 3000),
    ],
)
def test_rejected_version(quality, reliability, latency):

    register("v1")

    response = evaluate(
        "v1", quality, reliability, latency
    )

    assert response.json()["status"] == "rejected"
    assert activate("v1").status_code == 409


def test_candidate_activation_blocked():

    register("v1")

    assert activate("v1").status_code == 409


def test_approved_activation():

    prepare_version("v1")

    assert active_version()["version"] == "v1"


def test_previous_version_tracking():

    prepare_version("v1")
    prepare_version("v2")

    assert active_version()["previous_version"] == "v1"


def test_healthy_version():

    prepare_version("v1")
    prepare_version("v2")

    response = observe("v2")

    assert response.status_code == 200
    assert response.json()["rolled_back"] is False
    assert active_version()["version"] == "v2"


@pytest.mark.parametrize(
    "quality,reliability,latency",
    [
        (0.40, 0.99, 250),
        (0.90, 0.80, 250),
        (0.90, 0.99, 3000),
    ],
)
def test_automatic_rollback(quality, reliability, latency):

    prepare_version("v1")
    prepare_version("v2")

    response = observe(
        "v2", quality, reliability, latency
    )

    assert response.status_code == 200
    assert response.json()["rolled_back"] is True
    assert active_version()["version"] == "v1"
    assert activate("v2").status_code == 409


def test_manual_rollback():

    prepare_version("v1")
    prepare_version("v2")

    response = client.post(
        f"{BASE}/rollback",
        json={"model": MODEL},
    )

    assert response.status_code == 200
    assert active_version()["version"] == "v1"


def test_rollback_without_previous_version():

    prepare_version("v1")

    response = client.post(
        f"{BASE}/rollback",
        json={"model": MODEL},
    )

    assert response.status_code == 409


def test_degradation_without_previous_version():

    prepare_version("v1")

    response = observe("v1", quality=0.30)

    assert response.status_code == 200
    assert response.json()["degraded"] is True
    assert response.json()["rolled_back"] is False


def test_inactive_version_observation():

    prepare_version("v1")
    prepare_version("v2")

    assert observe("v1").status_code == 409


def test_invalid_metrics():

    register("v1")

    assert evaluate("v1", quality=1.50).status_code == 422


def test_version_listing():

    register("v1")
    register("v2")

    response = client.get(
        f"{BASE}/models/{MODEL}/versions"
    )

    assert response.status_code == 200
    assert len(response.json()["versions"]) == 2


def test_audit_history():

    prepare_version("v1")
    prepare_version("v2")

    observe("v2", quality=0.30)

    response = client.get(
        f"{BASE}/models/{MODEL}/history"
    )

    actions = [
        event["action"]
        for event in response.json()["events"]
    ]

    assert "registered" in actions
    assert "approved" in actions
    assert "activated" in actions
    assert "degradation_detected" in actions
    assert "automatic_rollback" in actions


def test_unsupported_runtime_activation_blocked():

    version = "unsupported-version"

    assert register(version).status_code == 201
    assert evaluate(version).status_code == 200

    response = activate(version)

    assert response.status_code == 409
    assert active_version() is None


@pytest.mark.parametrize(
    "version",
    ["v1", "v2", "v1.0.0", "v2.0.0"],
)
def test_supported_runtime_activation(version):

    prepare_version(version)

    assert active_version()["version"] == version
