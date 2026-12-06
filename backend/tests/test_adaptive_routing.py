import pytest

from backend.app.routing import adaptive
from backend.app.routing.profiles import load_model_profiles


def make_statistics(attempts, successes, latency=250.0):

    return {
        "attempts": attempts,
        "successes": successes,
        "failures": attempts - successes,
        "timeouts": 0,
        "reliability": successes / attempts,
        "average_latency_ms": latency,
    }


def find_model(profiles, model="intelliroute-lite"):

    return next(
        profile for profile in profiles
        if profile.model == model
    )


def test_insufficient_attempts_preserve_baseline(monkeypatch):

    baseline = find_model(load_model_profiles())

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(4, 1)
        },
    )

    updated = find_model(adaptive.load_adaptive_profiles())

    assert updated == baseline


def test_sufficient_attempts_update_reliability(monkeypatch):

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(5, 2)
        },
    )

    updated = find_model(adaptive.load_adaptive_profiles())

    assert updated.reliability == pytest.approx(0.4)


def test_live_latency_updates_profile(monkeypatch):

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(10, 8, 350.0)
        },
    )

    updated = find_model(adaptive.load_adaptive_profiles())

    assert updated.latency_ms == 350.0


def test_missing_latency_preserves_baseline(monkeypatch):

    baseline = find_model(load_model_profiles())

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(5, 0, None)
        },
    )

    updated = find_model(adaptive.load_adaptive_profiles())

    assert updated.reliability == 0.0
    assert updated.latency_ms == baseline.latency_ms


def test_quality_and_cost_remain_unchanged(monkeypatch):

    baseline = find_model(load_model_profiles())

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(10, 5)
        },
    )

    updated = find_model(adaptive.load_adaptive_profiles())

    assert updated.quality == baseline.quality
    assert updated.cost_usd == baseline.cost_usd


def test_other_models_remain_unchanged(monkeypatch):

    baseline = load_model_profiles()

    monkeypatch.setattr(
        adaptive,
        "get_provider_statistics",
        lambda simulated=True: {
            "intelliroute-lite": make_statistics(10, 5)
        },
    )

    updated = adaptive.load_adaptive_profiles()

    for profile in baseline:

        if profile.model != "intelliroute-lite":

            assert find_model(updated, profile.model) == profile

def test_real_adaptive_profiles(monkeypatch):
    from backend.app.routing.optimizer import ModelProfile

    baseline = ModelProfile(
        model="intelliroute-lite",
        quality=0.65,
        cost_usd=0.0,
        latency_ms=6000.0,
        reliability=1.0,
        simulated=False,
    )

    def real_profiles(task_type=None, mode="simulated"):
        assert mode == "real"
        return [baseline]

    def real_statistics(simulated=True):
        assert simulated is False
        return {
            "intelliroute-lite": make_statistics(
                10, 8, 4500.0
            )
        }

    monkeypatch.setattr(
        adaptive, "load_model_profiles", real_profiles
    )

    monkeypatch.setattr(
        adaptive, "get_provider_statistics", real_statistics
    )

    updated = find_model(
        adaptive.load_adaptive_profiles(
            "coding", mode="real"
        )
    )

    assert updated.simulated is False
    assert updated.reliability == pytest.approx(0.8)
    assert updated.latency_ms == 4500.0
    assert updated.quality == baseline.quality
    assert updated.cost_usd == baseline.cost_usd
