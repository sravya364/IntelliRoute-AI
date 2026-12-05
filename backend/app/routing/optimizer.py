import math

from dataclasses import dataclass

from backend.app.routing.policies import (
    RoutingStrategy,
    ROUTING_POLICIES,
)


@dataclass(frozen=True)
class ModelProfile:

    model: str
    quality: float
    cost_usd: float
    latency_ms: float
    reliability: float
    simulated: bool = True


@dataclass(frozen=True)
class ModelScore:

    model: str
    quality_score: float
    cost_score: float
    latency_score: float
    reliability_score: float
    overall_score: float
    simulated: bool


def validate_profile(profile):

    values = (
        profile.quality,
        profile.cost_usd,
        profile.latency_ms,
        profile.reliability,
    )

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Metrics must be finite")

    if not 0 <= profile.quality <= 1:
        raise ValueError("Invalid quality score")

    if not 0 <= profile.reliability <= 1:
        raise ValueError("Invalid reliability score")

    if profile.cost_usd < 0:
        raise ValueError("Invalid cost")

    if profile.latency_ms < 0:
        raise ValueError("Invalid latency")


def inverse_normalize(value, minimum, maximum):

    if maximum == minimum:
        return 1.0

    return 1.0 - (
        (value - minimum) / (maximum - minimum)
    )


def rank_models(
    profiles,
    strategy=RoutingStrategy.BALANCED,
):

    profiles = list(profiles)

    if not profiles:
        raise ValueError("No model profiles available")

    if len({p.model for p in profiles}) != len(profiles):
        raise ValueError("Duplicate model profiles")

    if len({p.simulated for p in profiles}) != 1:
        raise ValueError("Cannot mix simulated and real profiles")

    strategy = RoutingStrategy(strategy)

    weights = ROUTING_POLICIES[strategy]

    for profile in profiles:
        validate_profile(profile)

    min_cost = min(p.cost_usd for p in profiles)
    max_cost = max(p.cost_usd for p in profiles)

    min_latency = min(p.latency_ms for p in profiles)
    max_latency = max(p.latency_ms for p in profiles)

    scores = []

    for profile in profiles:

        cost_score = inverse_normalize(
            profile.cost_usd,
            min_cost,
            max_cost,
        )

        latency_score = inverse_normalize(
            profile.latency_ms,
            min_latency,
            max_latency,
        )

        overall = (
            profile.quality * weights.quality
            + cost_score * weights.cost
            + latency_score * weights.latency
            + profile.reliability * weights.reliability
        )

        scores.append(
            ModelScore(
                model=profile.model,
                quality_score=profile.quality,
                cost_score=cost_score,
                latency_score=latency_score,
                reliability_score=profile.reliability,
                overall_score=overall,
                simulated=profile.simulated,
            )
        )

    return sorted(
        scores,
        key=lambda item: (
            -item.overall_score,
            item.model,
        ),
    )


def select_best_model(
    profiles,
    strategy=RoutingStrategy.BALANCED,
):

    return rank_models(profiles, strategy)[0]
