import json

from pathlib import Path

from backend.app.routing.optimizer import ModelProfile


ROOT_DIR = Path(__file__).resolve().parents[3]

REPORT_PATH = (
    ROOT_DIR
    / "benchmarks"
    / "agent_mock_baseline_v1.json"
)


def load_model_profiles(task_type=None, path=None, mode="simulated"):

    if mode not in {"simulated", "real"}:
        raise ValueError("Unsupported benchmark mode")

    default_path = (
        ROOT_DIR / "benchmarks" / "agent_real_baseline_v1.json"
        if mode == "real"
        else REPORT_PATH
    )

    path = Path(path) if path is not None else default_path

    report = json.loads(
        path.read_text(encoding="utf-8")
    )

    if report["benchmark_mode"] != mode:
        raise ValueError("Unsupported benchmark mode")

    if task_type is None:

        records = [
            {"model": model, **metrics}
            for model, metrics
            in report["model_summaries"].items()
        ]

    else:

        records = [
            item
            for item in report["model_task_summaries"]
            if item["task_type"] == task_type
        ]

    profiles = []

    for record in records:

        total = record["total_evaluations"]
        completed = record["completed_evaluations"]

        if total <= 0 or completed <= 0:
            continue

        profiles.append(
            ModelProfile(
                model=record["model"],
                quality=record["average_quality_score"],
                cost_usd=(
                    record["total_cost_usd"] / completed
                ),
                latency_ms=record["average_latency_ms"],
                reliability=completed / total,
                simulated=(mode == "simulated"),
            )
        )

    if not profiles:
        raise ValueError("No usable benchmark profiles")

    return profiles
