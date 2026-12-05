from dataclasses import dataclass

from backend.app.providers.base import ProviderResponse


@dataclass(frozen=True)
class ProviderAttempt:
    model: str
    status: str
    latency_ms: float
    error: str | None = None
    version: str | None = None
    activated_at: str | None = None


@dataclass(frozen=True)
class RecoveryResult:
    primary_model: str
    selected_model: str
    fallback_used: bool
    total_latency_ms: float
    attempts: tuple[ProviderAttempt, ...]
    response: ProviderResponse


class AllProvidersFailedError(RuntimeError):
    def __init__(self, attempts):
        self.attempts = tuple(attempts)
        super().__init__("All available providers failed")
