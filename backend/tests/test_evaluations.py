import pytest

from backend.app.evaluations.schemas import EvaluationCase
from backend.app.evaluations.scorer import evaluate_response
from backend.app.evaluations.dataset import load_evaluation_cases
from backend.app.providers.base import ProviderResponse


def make_response(content):
    return ProviderResponse(
        model="test-model",
        content=content,
        input_tokens=7,
        output_tokens=len(content.split()),
        cost_usd=0.0,
        latency_ms=100.0,
        simulated=True,
    )


@pytest.fixture
def evaluation_case():
    return EvaluationCase(
        case_id="TEST-001",
        prompt="What is the capital of India?",
        expected_answer="New Delhi",
        category="factual",
        difficulty="simple",
        required_keywords=("New Delhi",),
    )


def test_correct_answer(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("New Delhi")
    )

    assert result.overall_score == 1.0
    assert result.passed is True


def test_incorrect_answer(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("Mumbai")
    )

    assert result.overall_score == 0.0
    assert result.passed is False


def test_partial_answer(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("Delhi")
    )

    assert 0 < result.overall_score < 0.70
    assert result.passed is False


def test_empty_answer(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("")
    )

    assert result.overall_score == 0.0
    assert result.passed is False


def test_case_insensitive_evaluation(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("NEW DELHI!")
    )

    assert result.overall_score == 1.0


def test_dataset_loading():
    cases = load_evaluation_cases()

    assert len(cases) >= 5
    assert len({case.case_id for case in cases}) == len(cases)


def test_score_bounds(evaluation_case):
    result = evaluate_response(
        evaluation_case,
        make_response("The capital is New Delhi")
    )

    assert 0 <= result.overall_score <= 1
