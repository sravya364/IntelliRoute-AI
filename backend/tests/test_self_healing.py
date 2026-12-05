import pytest

from unittest.mock import AsyncMock

from backend.app.providers.runtime import VERSIONED_PROVIDERS
from backend.app.services.generation import generate_response
from backend.app.versioning.registry import (
    register_version,
    evaluate_version,
    activate_version,
    get_active_version,
    get_version_history,
)
from backend.app.versioning.monitor import monitor_active_version

MODEL = "intelliroute-lite"


def deploy(version):
    register_version(MODEL, version)
    evaluate_version(MODEL, version, 0.90, 0.99, 200)
    activate_version(MODEL, version)


def test_monitor_without_active_version():
    result = monitor_active_version(MODEL)

    assert result["status"] == "no_active_version"


def test_monitor_insufficient_observations():
    deploy("v1.0.0")

    result = monitor_active_version(MODEL)

    assert result["status"] == "insufficient_observations"


@pytest.mark.asyncio
async def test_healthy_runtime_monitoring():
    deploy("v1.0.0")
    deploy("v2.0.0")

    for _ in range(5):
        result = await generate_response("Hello")

    monitoring = result["runtime_monitoring"][0]

    assert monitoring["status"] == "evaluated"
    assert monitoring["observed_reliability"] == 1.0
    assert monitoring["rolled_back"] is False
    assert get_active_version(MODEL)["version"] == "v2.0.0"


@pytest.mark.asyncio
async def test_automatic_runtime_self_healing(monkeypatch):
    deploy("v1.0.0")
    deploy("v2.0.0")

    provider = VERSIONED_PROVIDERS[(MODEL, "v2.0.0")]

    monkeypatch.setattr(
        provider,
        "generate",
        AsyncMock(
            side_effect=RuntimeError("Simulated provider failure")
        ),
    )

    for _ in range(5):
        result = await generate_response("Hello")

        assert result["recovery"]["fallback_used"] is True

    assert get_active_version(MODEL)["version"] == "v1.0.0"

    monitoring = result["runtime_monitoring"][0]

    assert monitoring["rolled_back"] is True

    recovered = await generate_response("Hello")

    assert recovered["response"]["version"] == "v1.0.0"
    assert recovered["recovery"]["fallback_used"] is False

    events = get_version_history(MODEL)

    assert any(
        event["action"] == "automatic_rollback"
        for event in events
    )
