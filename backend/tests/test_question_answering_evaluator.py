import pytest

from dataclasses import replace

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import AgentEvaluationCase
from backend.app.agents.question_answering import (
    evaluate_question_answering,
)
from backend.app.agents.scoring import calculate_weighted_score


REFERENCE = (
    "Kubernetes automates container deployment "
    "scaling and management."
)


CASE = AgentEvaluationCase(
    case_id="qa_001",
    task_type=TaskType.QUESTION_ANSWERING,
    prompt="What is Kubernetes used for?",
    expected_answer=REFERENCE,
    difficulty="easy",
    required_keywords=(
        "deployment",
        "scaling",
        "management",
    ),
)


def get_score(content, case=CASE):
    return calculate_weighted_score(
        evaluate_question_answering(case, content)
    )


def test_complete_answer():
    assert get_score(REFERENCE) == pytest.approx(1.0)


def test_partial_answer():
    score = get_score(
        "Kubernetes automates container deployment."
    )
    assert score == pytest.approx(0.6636363636)
    assert score < 0.70


def test_incorrect_answer():
    score = get_score(
        "Kubernetes is a programming language."
    )
    assert score == pytest.approx(0.1233333333)
    assert score < 0.70


def test_unrelated_answer():
    assert get_score(
        "The capital of India is New Delhi."
    ) == 0.0


def test_empty_answer():
    assert get_score("") == 0.0


def test_whitespace_answer():
    assert get_score("   \n   ") == 0.0


def test_case_insensitive_answer():
    assert get_score(
        REFERENCE.upper()
    ) == pytest.approx(1.0)


def test_without_required_keywords():
    case = replace(CASE, required_keywords=())
    assert get_score(REFERENCE, case) == pytest.approx(1.0)


def test_empty_reference():
    case = replace(CASE, expected_answer="")
    assert get_score(REFERENCE, case) == 0.0


def test_keyword_boundary():
    case = replace(
        CASE,
        expected_answer="deployment",
        required_keywords=("deployment",),
    )

    metrics = evaluate_question_answering(
        case, "deployments"
    )

    scores = {
        metric.name: metric.score
        for metric in metrics
    }

    assert scores["concept_coverage"] == 0.0


def test_metric_weights():
    metrics = evaluate_question_answering(
        CASE, REFERENCE
    )

    assert len(metrics) == 3

    assert sum(
        metric.weight for metric in metrics
    ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "content",
    [
        REFERENCE,
        "",
        "Kubernetes",
        "Unrelated information",
    ],
)
def test_metric_score_bounds(content):
    metrics = evaluate_question_answering(
        CASE, content
    )

    assert all(
        0.0 <= metric.score <= 1.0
        for metric in metrics
    )
