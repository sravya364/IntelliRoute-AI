from backend.app.providers.mock import MockProvider, PROVIDERS
from backend.app.monitoring.database import get_connection
from contextlib import closing
from backend.app.core.config import settings
from backend.app.providers.factory import get_providers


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
    provider, version, _ = get_runtime_snapshot(model)
    return provider, version


def get_runtime_snapshot(model):
    if settings.provider_mode != "mock":
        return get_providers()[model], None, None

    with closing(get_connection()) as connection:
        active = connection.execute("""
            SELECT a.version, a.activated_at, v.simulated, v.status
            FROM active_model_versions AS a
            JOIN model_versions AS v
              ON a.model = v.model
             AND a.version = v.version
            WHERE a.model = ?
        """, (model,)).fetchone()

    if active is None:
        return PROVIDERS[model], None, None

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

    return provider, version, active["activated_at"]
