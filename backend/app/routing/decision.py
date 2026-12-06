from dataclasses import asdict
from backend.app.core.config import settings

from backend.app.agents.classifier import classify_task
from backend.app.routing.router import route_prompt
from backend.app.routing.adaptive import load_adaptive_profiles
from backend.app.routing.optimizer import rank_models
from backend.app.routing.profiles import load_model_profiles
from backend.app.providers.factory import get_providers
from backend.app.routing.fallback import get_fallback_chain
from backend.app.routing.policies import (
    RoutingStrategy,
    ROUTING_POLICIES,
)


def explain_routing(
    prompt,
    strategy=RoutingStrategy.BALANCED,
):

    strategy = RoutingStrategy(strategy)

    classification = classify_task(prompt)

    baseline = route_prompt(prompt)

    if settings.provider_mode == "ollama":
        available = set(get_providers())

        try:
            profiles = load_adaptive_profiles(
                classification.task_type.value,
                mode="real",
            )
            profiles = [
                profile for profile in profiles
                if profile.model in available
            ]

            if not profiles:
                raise ValueError("No enabled benchmark profiles")

        except (OSError, ValueError, KeyError):
            selected_model = next(
                model for model in get_fallback_chain(baseline.model)
                if model in available
            )

            return {
                "strategy": strategy.value,
                "task_type": classification.task_type.value,
                "classification_reason": classification.reason,
                "complexity": baseline.complexity,
                "baseline_model": baseline.model,
                "selected_model": selected_model,
                "selection_score": None,
                "selection_reason": (
                    "Complexity-based routing is used until "
                    "real benchmark profiles are available."
                ),
                "weights": asdict(ROUTING_POLICIES[strategy]),
                "rankings": [],
                "profiles": [],
                "simulated": False,
            }

    else:
        profiles = load_adaptive_profiles(
            classification.task_type.value
        )

    rankings = rank_models(profiles, strategy)

    selected = rankings[0]

    return {
        "strategy": strategy.value,
        "task_type": classification.task_type.value,
        "classification_reason": classification.reason,
        "complexity": baseline.complexity,
        "baseline_model": baseline.model,
        "selected_model": selected.model,
        "selection_score": round(
            selected.overall_score, 4
        ),
        "selection_reason": (
            f"{selected.model} achieved the highest "
            f"weighted score under the "
            f"{strategy.value} strategy"
        ),
        "weights": asdict(
            ROUTING_POLICIES[strategy]
        ),
        "rankings": [
            asdict(item)
            for item in rankings
        ],
        "profiles": [
            asdict(profile)
            for profile in profiles
        ],
        "simulated": selected.simulated,
    }
