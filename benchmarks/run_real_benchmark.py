import asyncio
import hashlib
import json
import platform

from datetime import datetime, timezone
from pathlib import Path

import httpx

from backend.app.agents.benchmark import run_agent_benchmark
from backend.app.agents.dataset import load_agent_cases
from backend.app.providers.factory import get_providers
from backend.app.core.config import settings


ROOT = Path(__file__).resolve().parents[1]


async def main():

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            f"{settings.ollama_base_url.rstrip('/')}/api/tags"
        )
        response.raise_for_status()

    installed = {
        item["name"]: item
        for item in response.json()["models"]
    }

    providers = {
        name: provider
        for name, provider in get_providers("ollama").items()
        if provider.ollama_model in installed
    }

    if not providers:
        raise RuntimeError("No configured models are installed.")

    cases = load_agent_cases()

    print("Available models:", list(providers))
    print("Evaluation cases:", len(cases))
    print("Total evaluations:", len(providers) * len(cases))
    print("Starting real benchmark...", flush=True)

    report = await run_agent_benchmark(
        cases=cases,
        providers=providers,
        timeout=settings.ollama_timeout + 5,
    )

    report["benchmark_mode"] = "real"
    report["dataset_version"] = "agent_v1"
    report["generated_at"] = datetime.now(timezone.utc).isoformat()

    report["dataset_sha256"] = hashlib.sha256(
        (ROOT / "datasets/agent_evaluation_cases.json").read_bytes()
    ).hexdigest()

    report["environment"] = {
        "platform": platform.system(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }

    report["provider_models"] = {
        name: {
            "model": provider.ollama_model,
            "digest": installed[provider.ollama_model].get("digest"),
        }
        for name, provider in providers.items()
    }

    path = ROOT / "benchmarks/agent_real_baseline_v1.json"
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)

    print(json.dumps(report["model_summaries"], indent=2))
    print("Report saved:", path)


if __name__ == "__main__":
    asyncio.run(main())
