import re
from decimal import Decimal, InvalidOperation

from backend.app.agents.schemas import (
    AgentEvaluationCase,
    EvaluationMetric,
)

from backend.app.evaluations.scorer import normalize, tokenize



def answers_match(actual: str, expected: str) -> bool:
    actual = actual.strip()
    expected = expected.strip()

    if not actual or not expected:
        return False

    try:
        actual_number = Decimal(actual)
        expected_number = Decimal(expected)

        if not actual_number.is_finite():
            return False

        if not expected_number.is_finite():
            return False

        return actual_number == expected_number

    except InvalidOperation:
        return actual.casefold() == expected.casefold()


def evaluate_reasoning(
    case: AgentEvaluationCase,
    content: str,
) -> tuple[EvaluationMetric, ...]:

    answer = normalize(content)
    expected = normalize(case.expected_answer)

    final_matches = re.findall(
        r"(?:final answer|answer|result)\s*[:=]\s*([^\n]+)",
        content,
        flags=re.IGNORECASE,
    )

    final_answer = (
        final_matches[-1].strip()
        if final_matches
        else content.strip()
    )

    correctness = float(
        answers_match(final_answer, case.expected_answer)
    )

    keywords = case.required_keywords

    if keywords:
        matched = sum(
            bool(re.search(
                r"\b" + re.escape(normalize(keyword)) + r"\b",
                answer,
            ))
            for keyword in keywords
        )

        concept_score = matched / len(keywords)
    else:
        concept_score = correctness

    expected_tokens = tokenize(case.expected_answer)
    response_tokens = tokenize(content)

    explanation_score = (
        len(expected_tokens & response_tokens)
        / len(expected_tokens)
        if expected_tokens else 0.0
    )

    return (
        EvaluationMetric(
            name="answer_correctness",
            score=correctness,
            weight=0.60,
            explanation="Normalized final answer comparison",
        ),
        EvaluationMetric(
            name="reasoning_concept_coverage",
            score=concept_score,
            weight=0.25,
            explanation="Required reasoning concepts detected",
        ),
        EvaluationMetric(
            name="explanation_coverage",
            score=explanation_score,
            weight=0.15,
            explanation="Expected answer token coverage",
        ),
    )
