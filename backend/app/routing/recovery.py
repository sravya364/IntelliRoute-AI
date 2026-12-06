import asyncio
import httpx

from backend.app.core.config import settings
from backend.app.providers.factory import get_providers
import time

from dataclasses import replace
from backend.app.providers.runtime import (
    get_runtime_snapshot as get_runtime_provider,
)

from backend.app.routing.fallback import (
    get_fallback_chain,
    PROVIDER_TIMEOUT_SECONDS,
)

from backend.app.routing.recovery_schemas import (
    ProviderAttempt,
    RecoveryResult,
    AllProvidersFailedError,
)


async def generate_with_fallback(
    prompt: str,
    primary_model: str,
) -> RecoveryResult:

    attempts = []
    request_start = time.perf_counter()

    available = (
        set(get_providers())
        if settings.provider_mode == "ollama"
        else None
    )

    for model in get_fallback_chain(primary_model):

        if available is not None and model not in available:
            continue

        attempt_start = time.perf_counter()
        version = None
        activated_at = None

        try:
            snapshot = get_runtime_provider(model)
            provider, version = snapshot[:2]
            activated_at = (
                snapshot[2] if len(snapshot) > 2 else None
            )

            response = await asyncio.wait_for(
                provider.generate(prompt),
                timeout=(
                    settings.ollama_timeout
                    if settings.provider_mode == "ollama"
                    else PROVIDER_TIMEOUT_SECONDS
                ),
            )

            response = replace(response, version=version)

        except Exception as exc:

            attempts.append(
                ProviderAttempt(
                    model=model,
                    status="timeout" if isinstance(
                        exc, (TimeoutError, httpx.TimeoutException)
                    ) else "failed",
                    latency_ms=round(
                        (time.perf_counter() - attempt_start) * 1000,
                        2,
                    ),
                    error=type(exc).__name__,
                    version=version,
                    activated_at=activated_at,
                )
            )

            continue

        attempts.append(
            ProviderAttempt(
                model=model,
                status="success",
                version=version,
                activated_at=activated_at,
                latency_ms=round(
                    (time.perf_counter() - attempt_start) * 1000,
                    2,
                ),
            )
        )

        return RecoveryResult(
            primary_model=primary_model,
            selected_model=model,
            fallback_used=model != primary_model,
            total_latency_ms=round(
                (time.perf_counter() - request_start) * 1000,
                2,
            ),
            attempts=tuple(attempts),
            response=response,
        )

    raise AllProvidersFailedError(attempts)
