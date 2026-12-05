import math

from backend.app.agents.classifier import TaskType

from backend.app.agents.schemas import (
    AgentEvaluationCase,
    AgentEvaluationResult,
)

from backend.app.agents.coding import evaluate_coding
from backend.app.agents.reasoning import evaluate_reasoning
from backend.app.agents.summarization import evaluate_summarization

from backend.app.agents.question_answering import (
    evaluate_question_answering,
)

from backend.app.agents.scoring import calculate_weighted_score
from backend.app.providers.base import ProviderResponse


DEFAULT_PASS_THRESHOLD = 0.70


EVALUATORS = {
    TaskType.CODING: evaluate_coding,
    TaskType.REASONING: evaluate_reasoning,
    TaskType.SUMMARIZATION: evaluate_summarization,
    TaskType.QUESTION_ANSWERING: evaluate_question_answering,
}


def evaluate_agent_response(
    case: AgentEvaluationCase,
    response: ProviderResponse,
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
) -> AgentEvaluationResult:

    if (
        not math.isfinite(pass_threshold)
        or not 0.0 < pass_threshold <= 1.0
    ):
        raise ValueError(
            "Pass threshold must be greater than 0 and at most 1"
        )

    evaluator = EVALUATORS.get(case.task_type)

    if evaluator is None:
        raise ValueError(
            f"Unsupported task type: {case.task_type}"
        )

    metrics = evaluator(case, response.content)

    overall_score = calculate_weighted_score(metrics)

    return AgentEvaluationResult(
        case_id=case.case_id,
        task_type=case.task_type,
        model=response.model,
        metrics=metrics,
        overall_score=round(overall_score, 4),
        passed=overall_score >= pass_threshold,
        latency_ms=response.latency_ms,
        cost_usd=response.cost_usd,
        simulated=response.simulated,
    )
