import pytest

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import (
    AgentEvaluationCase,
    EvaluationMetric,
)
from backend.app.agents.coding import evaluate_coding
from backend.app.agents.scoring import calculate_weighted_score


CASE = AgentEvaluationCase(
    case_id="coding_001",
    task_type=TaskType.CODING,
    prompt="Write a Python function to reverse a string",
    expected_answer="def reverse_string(text): return text[::-1]",
    difficulty="easy",
    required_keywords=("return",),
    expected_functions=("reverse_string",),
)


def get_score(content):
    metrics = evaluate_coding(CASE, content)
    return calculate_weighted_score(metrics)


def test_valid_code():
    assert get_score(
        "def reverse_string(text):\n"
        "    return text[::-1]"
    ) == pytest.approx(1.0)


def test_wrong_function_name():
    assert get_score(
        "def reverse(text):\n"
        "    return text[::-1]"
    ) == pytest.approx(0.65)


def test_invalid_syntax():
    assert get_score(
        "def reverse_string(text)\n"
        "    return text[::-1]"
    ) == 0.0


def test_empty_response():
    assert get_score("") == 0.0


def test_plain_text_response():
    assert get_score(
        "This is not Python code."
    ) == 0.0


def test_markdown_code_block():
    content = (
        "Here is your solution:\n"
        "```python\n"
        "def reverse_string(text):\n"
        "    return text[::-1]\n"
        "```\n"
    )

    assert get_score(content) == pytest.approx(1.0)


def test_missing_keyword():
    assert get_score(
        "def reverse_string(text):\n"
        "    pass"
    ) == pytest.approx(0.75)


def test_oversized_code():
    assert get_score("x = 1\n" * 4000) == 0.0


def test_comment_only_code():
    assert get_score("# Python code") == 0.0


def test_weighted_score():
    metrics = (
        EvaluationMetric("syntax", 1.0, 0.40, ""),
        EvaluationMetric("functions", 0.80, 0.35, ""),
        EvaluationMetric("keywords", 0.60, 0.25, ""),
    )

    assert calculate_weighted_score(
        metrics
    ) == pytest.approx(0.83)


@pytest.mark.parametrize(
    "score, weight",
    [
        (-0.1, 1.0),
        (1.1, 1.0),
        (float("nan"), 1.0),
        (1.0, -1.0),
        (1.0, float("inf")),
        (1.0, 0.0),
    ],
)
def test_invalid_metric_values(score, weight):
    metrics = (
        EvaluationMetric("invalid", score, weight, ""),
    )

    with pytest.raises(ValueError):
        calculate_weighted_score(metrics)


def test_empty_metrics():
    with pytest.raises(ValueError):
        calculate_weighted_score(())
