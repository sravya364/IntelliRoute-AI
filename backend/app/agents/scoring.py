import math

from backend.app.agents.schemas import EvaluationMetric


def calculate_weighted_score(
    metrics: tuple[EvaluationMetric, ...],
) -> float:

    if not metrics:
        raise ValueError("At least one metric is required")

    for metric in metrics:
        if not math.isfinite(metric.score):
            raise ValueError("Score must be finite")

        if not 0.0 <= metric.score <= 1.0:
            raise ValueError("Score must be between 0 and 1")

        if not math.isfinite(metric.weight):
            raise ValueError("Weight must be finite")

        if metric.weight < 0:
            raise ValueError("Weight cannot be negative")

    total_weight = sum(
        metric.weight for metric in metrics
    )

    if total_weight <= 0:
        raise ValueError("Total weight must be positive")

    return sum(
        metric.score * metric.weight
        for metric in metrics
    ) / total_weight
