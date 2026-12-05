from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class RequestLog:
    request_id: str
    timestamp: str
    model: str
    complexity: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    status: str
    simulated: bool
    error: str | None = None
    primary_model: str | None = None
    fallback_used: bool = False
    attempt_count: int = 1
    attempts_json: str = "[]"


def create_request_id() -> str:
    return str(uuid4())


def current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()
