from dataclasses import dataclass


@dataclass(frozen=True)
class RoutingDecision:
    model: str
    complexity: str
    reason: str


def route_prompt(prompt: str) -> RoutingDecision:
    text = prompt.lower()
    word_count = len(text.split())

    complex_keywords = (
        "analyze", "optimize", "debug",
        "architecture", "algorithm",
        "distributed", "evaluate", "design"
    )

    moderate_keywords = (
        "explain", "compare", "summarize",
        "describe", "examples", "difference"
    )

    if word_count > 80 or any(
        word in text for word in complex_keywords
    ):
        return RoutingDecision(
            model="intelliroute-pro",
            complexity="complex",
            reason="Advanced task detected"
        )

    if word_count > 20 or any(
        word in text for word in moderate_keywords
    ):
        return RoutingDecision(
            model="intelliroute-balanced",
            complexity="moderate",
            reason="Moderate reasoning task detected"
        )

    return RoutingDecision(
        model="intelliroute-lite",
        complexity="simple",
        reason="Simple request detected"
    )
