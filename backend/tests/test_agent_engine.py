import pytest

from dataclasses import replace

from backend.app.agents.classifier import TaskType
from backend.app.agents.schemas import AgentEvaluationCase
from backend.app.agents.engine import evaluate_agent_response
from backend.app.providers.base import ProviderResponse


CASES = [
    AgentEvaluationCase(
        case_id="coding_001",
        task_type=TaskType.CODING,
        prompt="Write a Python function to reverse a string.",
        expected_answer="def reverse_string(s): return s[::-1]",
        difficulty="easy",
        required_keywords=("return",),
        expected_functions=("reverse_string",),
    ),
    AgentEvaluationCase(
        case_id="reasoning_001",
        task_type=TaskType.REASONING,
        prompt="Calculate 15 multiplied by 12.",
        expected_answer="180",
        difficulty="easy",
        required_keywords=("multiply", "15", "12"),
    ),
    AgentEvaluationCase(
        case_id="summary_001",
        task_type=TaskType.SUMMARIZATION,
        prompt="Summarize the information about Docker.",
        expected_answer=(
            "Docker packages applications and dependencies "
            "into isolated containers."
        ),
        difficulty="easy",
        required_keywords=(
            "applications", "dependencies", "containers"
        ),
    ),
    AgentEvaluationCase(
        case_id="qa_001",
        task_type=TaskType.QUESTION_ANSWERING,
        prompt="What is Kubernetes used for?",
        expected_answer=(
            "Kubernetes automates container deployment "
            "scaling and management."
        ),
        difficulty="easy",
        required_keywords=(
            "deployment", "scaling", "management"
        ),
    ),
]


ANSWERS = [
    "def reverse_string(s):\n    return s[::-1]",
    "Multiply 15 by 12.\nFinal answer: 180",
    CASES[2].expected_answer,
    CASES[3].expected_answer,
]


def make_response(content):
    return ProviderResponse(
        model="intelliroute-balanced",
        content=content,
        input_tokens=10,
        output_tokens=10,
        cost_usd=0.0001,
        latency_ms=500.0,
        simulated=True,
    )


@pytest.mark.parametrize(
    "case, answer",
    list(zip(CASES, ANSWERS)),
)
def test_correct_responses(case, answer):
    result = evaluate_agent_response(
        case, make_response(answer)
    )

    assert result.overall_score == 1.0
    assert result.passed is True
    assert result.task_type == case.task_type
    assert result.case_id == case.case_id


@pytest.mark.parametrize("case", CASES)
def test_empty_responses(case):
    result = evaluate_agent_response(
        case, make_response("")
    )

    assert result.overall_score == 0.0
    assert result.passed is False


@pytest.mark.parametrize(
    "case, answer",
    [
        (CASES[0], "def broken("),
        (CASES[1], "Final answer: 150"),
        (CASES[2], "Unrelated information"),
        (CASES[3], "Unrelated information"),
    ],
)
def test_incorrect_responses(case, answer):
    result = evaluate_agent_response(
        case, make_response(answer)
    )

    assert result.passed is False
    assert result.overall_score < 0.70


def test_provider_metadata():
    result = evaluate_agent_response(
        CASES[0], make_response(ANSWERS[0])
    )

    assert result.model == "intelliroute-balanced"
    assert result.latency_ms == 500.0
    assert result.cost_usd == 0.0001
    assert result.simulated is True


def test_custom_threshold():
    response = make_response("180")

    default_result = evaluate_agent_response(
        CASES[1], response
    )

    strict_result = evaluate_agent_response(
        CASES[1], response, pass_threshold=0.90
    )

    assert default_result.passed is True
    assert strict_result.passed is False


@pytest.mark.parametrize(
    "threshold",
    [
        -0.1,
        0.0,
        1.1,
        float("nan"),
        float("inf"),
    ],
)
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        evaluate_agent_response(
            CASES[0],
            make_response(ANSWERS[0]),
            pass_threshold=threshold,
        )


def test_unsupported_task_type():
    case = replace(
        CASES[0],
        task_type="unsupported",
    )

    with pytest.raises(ValueError):
        evaluate_agent_response(
            case, make_response(ANSWERS[0])
        )


@pytest.mark.parametrize("case", CASES)
def test_metric_score_bounds(case):
    result = evaluate_agent_response(
        case, make_response("Example response")
    )

    assert 0.0 <= result.overall_score <= 1.0

    assert all(
        0.0 <= metric.score <= 1.0
        for metric in result.metrics
    )
