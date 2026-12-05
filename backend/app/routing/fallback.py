FALLBACK_CHAINS = {
    "intelliroute-lite": (
        "intelliroute-lite",
        "intelliroute-balanced",
        "intelliroute-pro",
    ),
    "intelliroute-balanced": (
        "intelliroute-balanced",
        "intelliroute-pro",
        "intelliroute-lite",
    ),
    "intelliroute-pro": (
        "intelliroute-pro",
        "intelliroute-balanced",
        "intelliroute-lite",
    ),
}

PROVIDER_TIMEOUT_SECONDS = 5.0

MAX_PROVIDER_ATTEMPTS = 3


def get_fallback_chain(primary_model: str) -> tuple[str, ...]:
    if primary_model not in FALLBACK_CHAINS:
        raise ValueError(
            f"Unknown primary model: {primary_model}"
        )

    return FALLBACK_CHAINS[primary_model][:MAX_PROVIDER_ATTEMPTS]
