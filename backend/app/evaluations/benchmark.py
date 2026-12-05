from dataclasses import asdict

from backend.app.evaluations.dataset import load_evaluation_cases
from backend.app.evaluations.scorer import evaluate_response
from backend.app.providers.mock import PROVIDERS


async def run_benchmark():
    cases = load_evaluation_cases()

    results = []
    model_summaries = []

    for model_name, provider in PROVIDERS.items():
        model_results = []

        for case in cases:
            response = await provider.generate(case.prompt)

            result = evaluate_response(case, response)

            model_results.append(result)
            results.append(asdict(result))

        total = len(model_results)
        passed = sum(result.passed for result in model_results)

        model_summaries.append({
            "model": model_name,
            "total_cases": total,
            "passed_cases": passed,
            "failed_cases": total - passed,
            "pass_rate": round(
                passed / total * 100, 2
            ) if total else 0.0,
            "average_score": round(
                sum(r.overall_score for r in model_results) / total, 4
            ) if total else 0.0,
            "average_latency_ms": round(
                sum(r.latency_ms for r in model_results) / total, 2
            ) if total else 0.0,
            "total_cost_usd": round(
                sum(r.cost_usd for r in model_results), 8
            ),
            "simulated": True,
        })

    return {
        "total_models": len(PROVIDERS),
        "total_cases": len(cases),
        "total_evaluations": len(results),
        "model_summaries": model_summaries,
        "results": results,
    }
