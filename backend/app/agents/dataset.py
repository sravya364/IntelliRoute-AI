import json
from pathlib import Path

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import AgentEvaluationCase


ROOT_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    ROOT_DIR / "datasets" / "agent_evaluation_cases.json"
)


def load_agent_cases(path=None):

    path = Path(path) if path is not None else DATASET_PATH

    records = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    if not isinstance(records, list) or not records:
        raise ValueError("Dataset must contain evaluation cases")

    cases = []
    seen_ids = set()

    for record in records:

        case_id = record["case_id"]

        if not case_id.strip():
            raise ValueError("Empty case ID")

        if case_id in seen_ids:
            raise ValueError(f"Duplicate case ID: {case_id}")

        if record["difficulty"] not in {
            "easy", "medium", "hard"
        }:
            raise ValueError("Invalid difficulty")

        if not record["prompt"].strip():
            raise ValueError("Empty prompt")

        if not record["expected_answer"].strip():
            raise ValueError("Empty expected answer")

        seen_ids.add(case_id)

        cases.append(
            AgentEvaluationCase(
                case_id=case_id,
                task_type=TaskType(record["task_type"]),
                prompt=record["prompt"],
                expected_answer=record["expected_answer"],
                difficulty=record["difficulty"],
                required_keywords=tuple(
                    record.get("required_keywords", [])
                ),
                expected_functions=tuple(
                    record.get("expected_functions", [])
                ),
            )
        )

    return cases
