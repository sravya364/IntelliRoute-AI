from backend.app.versioning.observer import monitor_provider_attempts

from backend.app.core.config import settings

import json
import time

from dataclasses import asdict, replace
from fastapi import HTTPException

from backend.app.routing.router import route_prompt
from backend.app.routing.decision import explain_routing
from backend.app.routing.policies import RoutingStrategy
from backend.app.routing.recovery import generate_with_fallback
from backend.app.routing.recovery_schemas import AllProvidersFailedError

from backend.app.monitoring.database import save_request_log
from backend.app.monitoring.schemas import (
    RequestLog,
    create_request_id,
    current_timestamp,
)


async def generate_response(
    prompt: str,
    strategy: RoutingStrategy | None = None,
):
    request_id = create_request_id()
    timestamp = current_timestamp()
    decision = route_prompt(prompt)
    optimization = None

    if strategy is not None:
        try:
            optimization = explain_routing(prompt, strategy)

        except (ValueError, OSError, KeyError) as exc:
            raise HTTPException(
                status_code=503,
                detail="Routing profiles unavailable",
            ) from exc

        decision = replace(
            decision,
            model=optimization["selected_model"],
            reason=optimization["selection_reason"],
        )
    start = time.perf_counter()

    try:
        recovery = await generate_with_fallback(
            prompt=prompt,
            primary_model=decision.model,
        )

    except AllProvidersFailedError as exc:
        attempts = [
            asdict(attempt)
            for attempt in exc.attempts
        ]

        save_request_log(
            RequestLog(
                request_id=request_id,
                timestamp=timestamp,
                model=decision.model,
                complexity=decision.complexity,
                input_tokens=0,
                output_tokens=0,
                cost_usd=0.0,
                latency_ms=round(
                    (time.perf_counter() - start) * 1000, 2
                ),
                status="failed",
                simulated=settings.provider_mode == "mock",
                error=type(exc).__name__,
                primary_model=decision.model,
                fallback_used=len(attempts) > 1,
                attempt_count=len(attempts),
                attempts_json=json.dumps(attempts),
            )
        )

        monitor_provider_attempts(attempts)

        raise HTTPException(
            status_code=503,
            detail={
                "message": "All available providers failed",
                "request_id": request_id,
            },
        ) from exc

    response = recovery.response

    attempts = [
        asdict(attempt)
        for attempt in recovery.attempts
    ]

    save_request_log(
        RequestLog(
            request_id=request_id,
            timestamp=timestamp,
            model=response.model,
            complexity=decision.complexity,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_usd=response.cost_usd,
            latency_ms=recovery.total_latency_ms,
            status="success",
            simulated=response.simulated,
            primary_model=decision.model,
            fallback_used=recovery.fallback_used,
            attempt_count=len(attempts),
            attempts_json=json.dumps(attempts),
        )
    )

    runtime_monitoring = monitor_provider_attempts(attempts)

    return {
        "runtime_monitoring": runtime_monitoring,
        "request_id": request_id,
        "routing": asdict(decision),
        "optimization": optimization,
        "response": asdict(response),
        "recovery": {
            "primary_model": recovery.primary_model,
            "selected_model": recovery.selected_model,
            "fallback_used": recovery.fallback_used,
            "total_latency_ms": recovery.total_latency_ms,
            "attempt_count": len(attempts),
            "attempts": attempts,
        },
    }
