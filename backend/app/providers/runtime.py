from backend.app.providers.mock import MockProvider, PROVIDERS
from backend.app.monitoring.database import get_connection
from contextlib import closing


VERSIONED_PROVIDERS = {
    (model, version): MockProvider(
        model=model,
        delay=provider.delay * multiplier,
        token_price=provider.token_price,
    )
    for model, provider in PROVIDERS.items()
    for version, multiplier in [
        ("v1.0.0", 1.0),
        ("v2.0.0", 0.5),
        ("v1", 1.0),
        ("v2", 0.5),
    ]
}


def get_runtime_provider(model):
    with closing(get_connection()) as connection:
        active = connection.execute("""
            SELECT a.version, v.simulated, v.status
            FROM active_model_versions AS a
            JOIN model_versions AS v
              ON a.model = v.model
             AND a.version = v.version
            WHERE a.model = ?
        """, (model,)).fetchone()

    if active is None:
        return PROVIDERS[model], None

    version = active["version"]

    if not active["simulated"]:
        raise ValueError("Real version runtime is not configured")

    if active["status"] != "approved":
        raise ValueError("Active version is not approved")

    provider = VERSIONED_PROVIDERS.get((model, version))

    if provider is None:
        raise ValueError(
            f"No runtime configuration for {model}:{version}"
        )

    return provider, version
