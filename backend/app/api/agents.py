import json

from pathlib import Path
from collections import Counter

from fastapi import APIRouter, HTTPException

from backend.app.agents.dataset import load_agent_cases


router = APIRouter(
    prefix="/api/v1/agents",
    tags=["Agent Evaluations"],
)


ROOT_DIR = Path(__file__).resolve().parents[3]

REPORT_PATH = (
    ROOT_DIR
    / "benchmarks"
    / "agent_mock_baseline_v1.json"
)


def load_benchmark_report():

    if not REPORT_PATH.is_file():
        raise HTTPException(
            status_code=404,
            detail="Benchmark report not available",
        )

    try:
        return json.loads(
            REPORT_PATH.read_text(encoding="utf-8")
        )

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=500,
            detail="Unable to read benchmark report",
        )


@router.get("/dataset")
def get_dataset_summary():

    cases = load_agent_cases()

    return {
        "dataset_version": "agent_v1",
        "total_cases": len(cases),
        "task_distribution": dict(
            Counter(
                case.task_type.value
                for case in cases
            )
        ),
        "difficulty_distribution": dict(
            Counter(
                case.difficulty
                for case in cases
            )
        ),
    }


@router.get("/benchmark")
def get_agent_benchmark():
    return load_benchmark_report()


@router.get("/analytics")
def get_agent_analytics():

    report = load_benchmark_report()

    return {
        "benchmark_mode": report["benchmark_mode"],
        "dataset_version": report["dataset_version"],
        "generated_at": report["generated_at"],
        "summary": report["summary"],
        "model_summaries": report["model_summaries"],
        "task_summaries": report["task_summaries"],
        "model_task_summaries": report[
            "model_task_summaries"
        ],
    }


@router.get("/models/{model_name}")
def get_model_performance(model_name: str):

    report = load_benchmark_report()

    models = report["model_summaries"]

    if model_name not in models:
        raise HTTPException(
            status_code=404,
            detail="Model not found",
        )

    return {
        "model": model_name,
        "benchmark_mode": report["benchmark_mode"],
        "performance": models[model_name],
        "task_performance": [
            item
            for item in report["model_task_summaries"]
            if item["model"] == model_name
        ],
    }
