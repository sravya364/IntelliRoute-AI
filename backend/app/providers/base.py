from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProviderResponse:
    model: str
    content: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    simulated: bool
    version: str | None = None


class BaseProvider(ABC):

    @abstractmethod
    async def generate(self, prompt: str) -> ProviderResponse:
        pass
