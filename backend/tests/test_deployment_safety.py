from backend.app.versioning.registry import (
    register_version,
    evaluate_version,
    activate_version,
    get_active_version,
)

from backend.app.versioning.rollback import (
    check_degradation,
    rollback_version,
)

from backend.app.providers.runtime import get_runtime_snapshot


MODEL = "intelliroute-lite"


def prepare_versions():
    for version in ["v1.0.0", "v2.0.0"]:
        register_version(MODEL, version)

        evaluate_version(
            MODEL, version,
            quality=0.90,
            reliability=0.99,
            latency_ms=200,
        )


def test_runtime_snapshot_tracks_activation():
    prepare_versions()

    active = activate_version(MODEL, "v1.0.0")

    provider, version, activated_at = get_runtime_snapshot(MODEL)

    assert provider is not None
    assert version == "v1.0.0"
    assert activated_at == active["activated_at"]


def test_stale_version_cannot_trigger_rollback():
    prepare_versions()

    old = activate_version(MODEL, "v1.0.0")

    activate_version(MODEL, "v2.0.0")

    result = check_degradation(
        MODEL,
        "v1.0.0",
        quality=0.30,
        reliability=0.40,
        latency_ms=3000,
        expected_activation=old["activated_at"],
    )

    assert result["status"] == "stale_observation"
    assert result["rolled_back"] is False

    assert get_active_version(MODEL)["version"] == "v2.0.0"


def test_reactivated_version_rejects_old_observations():
    prepare_versions()

    activate_version(MODEL, "v1.0.0")
    old = activate_version(MODEL, "v2.0.0")

    rollback_version(MODEL)

    current = activate_version(MODEL, "v2.0.0")

    assert current["activated_at"] != old["activated_at"]

    result = check_degradation(
        MODEL,
        "v2.0.0",
        quality=0.30,
        reliability=0.40,
        latency_ms=3000,
        expected_activation=old["activated_at"],
    )

    assert result["status"] == "stale_observation"
    assert result["rolled_back"] is False

    assert get_active_version(MODEL)["version"] == "v2.0.0"


def test_current_deployment_can_trigger_rollback():
    prepare_versions()

    activate_version(MODEL, "v1.0.0")
    current = activate_version(MODEL, "v2.0.0")

    result = check_degradation(
        MODEL,
        "v2.0.0",
        quality=0.30,
        reliability=0.40,
        latency_ms=3000,
        expected_activation=current["activated_at"],
    )

    assert result["rolled_back"] is True
    assert get_active_version(MODEL)["version"] == "v1.0.0"
