import re

from backend.app.agents.schemas import (
    AgentEvaluationCase,
    EvaluationMetric,
)

from backend.app.evaluations.scorer import normalize, tokenize


def evaluate_question_answering(
    case: AgentEvaluationCase,
    content: str,
) -> tuple[EvaluationMetric, ...]:

    answer = normalize(content)

    answer_tokens = tokenize(content)
    expected_tokens = tokenize(case.expected_answer)

    correctness = 0.0
    coverage = 0.0
    relevance = 0.0

    if answer_tokens and expected_tokens:

        common_tokens = answer_tokens & expected_tokens

        precision = (
            len(common_tokens) / len(answer_tokens)
        )

        recall = (
            len(common_tokens) / len(expected_tokens)
        )

        if precision + recall > 0:
            correctness = (
                2 * precision * recall
                / (precision + recall)
            )

        relevance = precision

        if case.required_keywords:

            matched = sum(
                bool(re.search(
                    r"\b" + re.escape(normalize(keyword)) + r"\b",
                    answer,
                ))
                for keyword in case.required_keywords
            )

            coverage = matched / len(case.required_keywords)

        else:
            coverage = recall

    return (
        EvaluationMetric(
            name="answer_correctness",
            score=correctness,
            weight=0.50,
            explanation="Reference answer token F1",
        ),
        EvaluationMetric(
            name="concept_coverage",
            score=coverage,
            weight=0.30,
            explanation="Required answer concepts detected",
        ),
        EvaluationMetric(
            name="answer_relevance",
            score=relevance,
            weight=0.20,
            explanation="Reference answer token precision",
        ),
    )
