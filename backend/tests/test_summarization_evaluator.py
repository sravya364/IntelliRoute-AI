import pytest

from dataclasses import replace

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import AgentEvaluationCase
from backend.app.agents.summarization import evaluate_summarization
from backend.app.agents.scoring import calculate_weighted_score


REFERENCE = (
    "Docker packages applications and dependencies "
    "into isolated containers."
)


CASE = AgentEvaluationCase(
    case_id="summary_001",
    task_type=TaskType.SUMMARIZATION,
    prompt="Summarize the information about Docker.",
    expected_answer=REFERENCE,
    difficulty="easy",
    required_keywords=(
        "applications",
        "dependencies",
        "containers",
    ),
)


def get_score(content, case=CASE):
    return calculate_weighted_score(
        evaluate_summarization(case, content)
    )


def get_metrics(content):
    return {
        metric.name: metric.score
        for metric in evaluate_summarization(CASE, content)
    }


def test_complete_summary():
    assert get_score(REFERENCE) == pytest.approx(1.0)


def test_incomplete_summary():
    score = get_score("Docker packages applications.")
    assert score == pytest.approx(0.6333333333)
    assert score < 0.70


def test_unrelated_summary():
    score = get_score("Python is a programming language.")
    assert score == pytest.approx(0.20)
    assert score < 0.70


def test_repetitive_summary():
    score = get_score((REFERENCE + " ") * 10)
    assert score < 0.70


def test_empty_summary():
    assert get_score("") == 0.0


def test_whitespace_summary():
    assert get_score("   \n   ") == 0.0


def test_case_insensitive_summary():
    assert get_score(
        REFERENCE.upper()
    ) == pytest.approx(1.0)


def test_repetition_detection():
    normal = get_metrics(REFERENCE)
    repeated = get_metrics((REFERENCE + " ") * 10)

    assert normal["repetition_control"] == 1.0
    assert repeated["repetition_control"] < 0.20


def test_conciseness_penalty():
    normal = get_metrics(REFERENCE)
    repeated = get_metrics((REFERENCE + " ") * 10)

    assert normal["conciseness"] == 1.0
    assert repeated["conciseness"] < normal["conciseness"]


def test_without_required_keywords():
    case = replace(CASE, required_keywords=())
    assert get_score(REFERENCE, case) == pytest.approx(1.0)


def test_empty_reference():
    case = replace(CASE, expected_answer="")
    assert get_score(REFERENCE, case) == 0.0


def test_metric_weights():
    metrics = evaluate_summarization(CASE, REFERENCE)

    assert len(metrics) == 4

    assert sum(
        metric.weight for metric in metrics
    ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "content",
    [
        REFERENCE,
        "",
        "Docker",
        (REFERENCE + " ") * 10,
    ],
)
def test_metric_score_bounds(content):
    metrics = evaluate_summarization(CASE, content)

    assert all(
        0.0 <= metric.score <= 1.0
        for metric in metrics
    )
