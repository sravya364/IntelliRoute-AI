import pytest

from backend.app.providers.runtime import (
    get_runtime_provider,
    VERSIONED_PROVIDERS,
)
from backend.app.providers.mock import PROVIDERS
from backend.app.routing.recovery import generate_with_fallback
from backend.app.versioning.registry import (
    register_version,
    evaluate_version,
    activate_version,
)
from backend.app.versioning.rollback import (
    rollback_version,
    check_degradation,
)

MODEL = "intelliroute-lite"


def deploy(version):
    register_version(MODEL, version)
    evaluate_version(MODEL, version, 0.85, 0.99, 200)
    activate_version(MODEL, version)


def test_default_runtime():
    provider, version = get_runtime_provider(MODEL)

    assert provider is PROVIDERS[MODEL]
    assert version is None


def test_version_activation_changes_runtime():
    deploy("v1.0.0")
    first, version = get_runtime_provider(MODEL)

    assert version == "v1.0.0"
    assert first.delay == 0.2

    deploy("v2.0.0")
    second, version = get_runtime_provider(MODEL)

    assert version == "v2.0.0"
    assert second.delay == 0.1
    assert first is not second


@pytest.mark.asyncio
async def test_generation_records_active_version():
    deploy("v2.0.0")

    result = await generate_with_fallback("Hello", MODEL)

    assert result.response.version == "v2.0.0"
    assert result.attempts[0].version == "v2.0.0"
    assert result.response.simulated is True


def test_manual_rollback_restores_runtime():
    deploy("v1.0.0")
    deploy("v2.0.0")

    rollback_version(MODEL)

    provider, version = get_runtime_provider(MODEL)

    assert version == "v1.0.0"
    assert provider is VERSIONED_PROVIDERS[(MODEL, "v1.0.0")]


@pytest.mark.asyncio
async def test_degradation_rollback_changes_execution():
    deploy("v1.0.0")
    deploy("v2.0.0")

    before = await generate_with_fallback("Hello", MODEL)

    assert before.response.version == "v2.0.0"

    rollback = check_degradation(
        MODEL, "v2.0.0", 0.40, 0.80, 2500
    )

    assert rollback["rolled_back"] is True

    after = await generate_with_fallback("Hello", MODEL)

    assert after.response.version == "v1.0.0"
    assert after.attempts[0].version == "v1.0.0"


def test_unconfigured_runtime_rejected():
    deploy("unsupported-version")

    with pytest.raises(ValueError, match="No runtime configuration"):
        get_runtime_provider(MODEL)
