import json
from pathlib import Path

from backend.app.evaluations.schemas import EvaluationCase


ROOT_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = ROOT_DIR / "datasets" / "evaluation_cases.json"


def load_evaluation_cases():
    with open(DATASET_PATH, encoding="utf-8") as file:
        records = json.load(file)

    cases = []

    for record in records:
        record["required_keywords"] = tuple(
            record.get("required_keywords", [])
        )

        cases.append(EvaluationCase(**record))

    return cases
