import asyncio
import time

from backend.app.providers.base import (
    BaseProvider,
    ProviderResponse,
)


class MockProvider(BaseProvider):

    def __init__(self, model, delay, token_price):
        self.model = model
        self.delay = delay
        self.token_price = token_price

    async def generate(self, prompt: str) -> ProviderResponse:
        start = time.perf_counter()

        await asyncio.sleep(self.delay)

        content = f"[SIMULATED: {self.model}] Request processed."

        input_tokens = max(1, len(prompt.split()))
        output_tokens = len(content.split())

        cost = (
            input_tokens + output_tokens
        ) * self.token_price

        latency = (time.perf_counter() - start) * 1000

        return ProviderResponse(
            model=self.model,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=round(cost, 8),
            latency_ms=round(latency, 2),
            simulated=True,
        )


PROVIDERS = {
    "intelliroute-lite": MockProvider(
        "intelliroute-lite", 0.2, 0.000001
    ),
    "intelliroute-balanced": MockProvider(
        "intelliroute-balanced", 0.5, 0.000005
    ),
    "intelliroute-pro": MockProvider(
        "intelliroute-pro", 1.0, 0.000015
    ),
}
