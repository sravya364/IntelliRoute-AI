import pytest

from backend.app.routing.optimizer import (
    ModelProfile,
    rank_models,
    select_best_model,
    inverse_normalize,
)

from backend.app.routing.policies import RoutingStrategy


PROFILES = [
    ModelProfile(
        "intelliroute-lite",
        0.65, 0.001, 200, 0.95
    ),
    ModelProfile(
        "intelliroute-balanced",
        0.85, 0.005, 500, 0.98
    ),
    ModelProfile(
        "intelliroute-pro",
        0.98, 0.015, 1000, 0.99
    ),
]


@pytest.mark.parametrize(
    "strategy",
    list(RoutingStrategy),
)
def test_ranking(strategy):

    results = rank_models(PROFILES, strategy)

    assert len(results) == 3

    assert all(
        0 <= r.overall_score <= 1
        for r in results
    )

    assert results[0].overall_score >= results[-1].overall_score


def test_economy_strategy():

    result = select_best_model(PROFILES, "economy")

    assert result.model == "intelliroute-lite"


def test_speed_strategy():

    result = select_best_model(PROFILES, "speed")

    assert result.model == "intelliroute-lite"


def test_performance_strategy():

    result = select_best_model(PROFILES, "performance")

    assert result.model == "intelliroute-balanced"


def test_balanced_strategy():

    result = select_best_model(PROFILES, "balanced")

    assert result.model == "intelliroute-lite"


def test_empty_profiles():

    with pytest.raises(ValueError):
        rank_models([])


def test_duplicate_profiles():

    with pytest.raises(ValueError):
        rank_models([PROFILES[0], PROFILES[0]])


@pytest.mark.parametrize(
    "quality,cost,latency,reliability",
    [
        (1.5, 0.001, 200, 0.95),
        (-0.1, 0.001, 200, 0.95),
        (0.8, -1, 200, 0.95),
        (0.8, 0.001, -200, 0.95),
        (0.8, 0.001, 200, 1.5),
        (float("nan"), 0.001, 200, 0.95),
    ],
)
def test_invalid_metrics(
    quality, cost, latency, reliability
):

    profile = ModelProfile(
        "invalid",
        quality,
        cost,
        latency,
        reliability,
    )

    with pytest.raises(ValueError):
        rank_models([profile])


def test_equal_normalization():

    assert inverse_normalize(5, 5, 5) == 1.0


def test_single_model():

    result = select_best_model([PROFILES[0]])

    assert result.model == PROFILES[0].model


def test_invalid_strategy():

    with pytest.raises(ValueError):
        rank_models(PROFILES, "unknown")


def test_mixed_profile_modes():

    real_profile = ModelProfile(
        "real-model",
        0.9, 0.001, 200, 0.99,
        simulated=False,
    )

    with pytest.raises(ValueError):
        rank_models([PROFILES[0], real_profile])


def test_simulated_metadata():

    assert select_best_model(PROFILES).simulated is True
