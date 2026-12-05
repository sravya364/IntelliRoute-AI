import pytest

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import AgentEvaluationCase
from backend.app.agents.reasoning import (
    evaluate_reasoning,
    answers_match,
)
from backend.app.agents.scoring import calculate_weighted_score


CASE = AgentEvaluationCase(
    case_id="reasoning_001",
    task_type=TaskType.REASONING,
    prompt="Calculate 15 multiplied by 12",
    expected_answer="180",
    difficulty="easy",
    required_keywords=("multiply", "15", "12"),
)


def get_score(content):
    return calculate_weighted_score(
        evaluate_reasoning(CASE, content)
    )


def test_correct_answer_with_explanation():
    assert get_score(
        "Multiply 15 by 12.\nFinal answer: 180"
    ) == pytest.approx(1.0)


def test_correct_answer_without_explanation():
    assert get_score("180") == pytest.approx(0.75)


def test_incorrect_answer():
    assert get_score(
        "Multiply 15 by 12.\nFinal answer: 150"
    ) == pytest.approx(0.25)


def test_empty_response():
    assert get_score("") == 0.0


def test_case_insensitive_final_answer():
    assert get_score(
        "Multiply 15 by 12.\nFINAL ANSWER: 180"
    ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "actual, expected, correct",
    [
        ("180", "180", True),
        ("180.0", "180", True),
        ("0.50", "0.5", True),
        ("-180", "180", False),
        ("1.5", "15", False),
        ("150", "180", False),
        ("", "180", False),
        ("NaN", "NaN", False),
        ("Infinity", "Infinity", False),
        ("New Delhi", "new delhi", True),
    ],
)
def test_answer_comparison(actual, expected, correct):
    assert answers_match(actual, expected) is correct
