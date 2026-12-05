import re

from backend.app.evaluations.schemas import (
    EvaluationCase,
    EvaluationResult,
)
from backend.app.providers.base import ProviderResponse


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def tokenize(text: str) -> set[str]:
    return set(normalize(text).split())


def evaluate_response(
    case: EvaluationCase,
    response: ProviderResponse,
    threshold: float = 0.70,
) -> EvaluationResult:

    answer = normalize(response.content)
    expected = normalize(case.expected_answer)

    answer_tokens = tokenize(response.content)
    expected_tokens = tokenize(case.expected_answer)

    if not answer or not expected:
        correctness = 0.0
    else:
        overlap = len(answer_tokens & expected_tokens)
        correctness = (
            2 * overlap /
            (len(answer_tokens) + len(expected_tokens))
        )

    keywords = case.required_keywords

    if keywords:
        matched = sum(
            bool(re.search(
                r"\b" + re.escape(normalize(keyword)) + r"\b",
                answer
            ))
            for keyword in keywords
        )
        relevance = matched / len(keywords)
    else:
        relevance = correctness

    completeness = (
        len(answer_tokens & expected_tokens) /
        len(expected_tokens)
        if expected_tokens else 0.0
    )

    overall = (
        correctness * 0.50 +
        relevance * 0.30 +
        completeness * 0.20
    )

    return EvaluationResult(
        case_id=case.case_id,
        model=response.model,
        correctness_score=round(correctness, 4),
        relevance_score=round(relevance, 4),
        completeness_score=round(completeness, 4),
        overall_score=round(overall, 4),
        passed=overall >= threshold,
        latency_ms=response.latency_ms,
        cost_usd=response.cost_usd,
        simulated=response.simulated,
    )
