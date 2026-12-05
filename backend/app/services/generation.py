import time
from dataclasses import asdict

from backend.app.routing.router import route_prompt
from backend.app.providers.mock import PROVIDERS
from backend.app.monitoring.database import save_request_log
from backend.app.monitoring.schemas import (
    RequestLog,
    create_request_id,
    current_timestamp,
)


async def generate_response(prompt: str):
    request_id = create_request_id()
    timestamp = current_timestamp()
    decision = route_prompt(prompt)
    start = time.perf_counter()

    try:
        provider = PROVIDERS[decision.model]
        response = await provider.generate(prompt)

    except Exception as exc:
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
                simulated=True,
                error=type(exc).__name__,
            )
        )
        raise

    save_request_log(
        RequestLog(
            request_id=request_id,
            timestamp=timestamp,
            model=response.model,
            complexity=decision.complexity,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_usd=response.cost_usd,
            latency_ms=response.latency_ms,
            status="success",
            simulated=response.simulated,
        )
    )

    return {
        "request_id": request_id,
        "routing": asdict(decision),
        "response": asdict(response),
    }
