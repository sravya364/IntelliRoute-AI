import asyncio
import time

from backend.app.providers.mock import PROVIDERS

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

    for model in get_fallback_chain(primary_model):

        attempt_start = time.perf_counter()

        try:
            provider = PROVIDERS[model]

            response = await asyncio.wait_for(
                provider.generate(prompt),
                timeout=PROVIDER_TIMEOUT_SECONDS,
            )

        except Exception as exc:

            attempts.append(
                ProviderAttempt(
                    model=model,
                    status="timeout" if isinstance(
                        exc, TimeoutError
                    ) else "failed",
                    latency_ms=round(
                        (time.perf_counter() - attempt_start) * 1000,
                        2,
                    ),
                    error=type(exc).__name__,
                )
            )

            continue

        attempts.append(
            ProviderAttempt(
                model=model,
                status="success",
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
