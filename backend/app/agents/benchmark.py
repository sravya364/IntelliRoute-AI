import asyncio

from dataclasses import asdict
from collections import defaultdict
from statistics import mean

from backend.app.agents.dataset import load_agent_cases
from backend.app.agents.engine import evaluate_agent_response
from backend.app.providers.mock import PROVIDERS


def summarize_results(results):

    completed = [
        result for result in results
        if result["status"] == "completed"
    ]

    passed = sum(
        result["passed"] for result in completed
    )

    return {
        "total_evaluations": len(results),
        "completed_evaluations": len(completed),
        "failed_evaluations": len(results) - len(completed),
        "passed_evaluations": passed,
        "pass_rate": round(
            passed / len(results) * 100, 2
        ) if results else 0.0,
        "average_quality_score": round(
            mean(r["overall_score"] for r in completed), 4
        ) if completed else None,
        "average_latency_ms": round(
            mean(r["latency_ms"] for r in completed), 2
        ) if completed else None,
        "total_cost_usd": round(
            sum(r["cost_usd"] for r in completed), 8
        ),
    }


async def run_agent_benchmark(cases=None, providers=None, timeout=10.0):

    if cases is None:
        cases = load_agent_cases()

    if providers is None:
        providers = PROVIDERS

    results = []
    model_groups = defaultdict(list)
    task_groups = defaultdict(list)
    model_task_groups = defaultdict(list)

    for model_name, provider in providers.items():

        for case in cases:

            try:
                response = await asyncio.wait_for(
                    provider.generate(case.prompt),
                    timeout=timeout,
                )

                evaluation = evaluate_agent_response(
                    case, response
                )

                record = asdict(evaluation)

                record["task_type"] = case.task_type.value
                record["difficulty"] = case.difficulty
                record["status"] = "completed"

            except Exception as error:

                record = {
                    "case_id": case.case_id,
                    "task_type": case.task_type.value,
                    "difficulty": case.difficulty,
                    "model": model_name,
                    "status": "failed",
                    "error": type(error).__name__,
                    "passed": False,
                }

            results.append(record)

            model_groups[model_name].append(record)

            task_groups[case.task_type.value].append(record)

            model_task_groups[
                (model_name, case.task_type.value)
            ].append(record)

    return {
        "total_models": len(providers),
        "total_cases": len(cases),
        "summary": summarize_results(results),
        "model_summaries": {
            model: summarize_results(records)
            for model, records in model_groups.items()
        },
        "task_summaries": {
            task: summarize_results(records)
            for task, records in task_groups.items()
        },
        "model_task_summaries": [
            {
                "model": model,
                "task_type": task,
                **summarize_results(records),
            }
            for (model, task), records
            in model_task_groups.items()
        ],
        "results": results,
    }
