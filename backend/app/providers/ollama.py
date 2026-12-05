import time

import httpx

from backend.app.providers.base import (
    BaseProvider,
    ProviderResponse,
)


class OllamaProvider(BaseProvider):

    def __init__(
        self,
        model,
        ollama_model,
        base_url="http://127.0.0.1:11434",
        timeout=120.0,
    ):
        self.model = model
        self.ollama_model = ollama_model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def generate(self, prompt: str) -> ProviderResponse:

        start = time.perf_counter()

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:

            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                },
            )

            response.raise_for_status()
            data = response.json()

        content = data.get("response")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Empty or invalid Ollama response")

        if data.get("done") is not True:
            raise ValueError("Incomplete Ollama response")

        latency = (time.perf_counter() - start) * 1000

        return ProviderResponse(
            model=self.model,
            content=content,
            input_tokens=int(data["prompt_eval_count"]),
            output_tokens=int(data["eval_count"]),
            cost_usd=0.0,
            latency_ms=round(latency, 2),
            simulated=False,
        )
