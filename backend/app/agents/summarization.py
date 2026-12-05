import re

from backend.app.agents.schemas import (
    AgentEvaluationCase,
    EvaluationMetric,
)

from backend.app.evaluations.scorer import normalize, tokenize


def evaluate_summarization(
    case: AgentEvaluationCase,
    content: str,
) -> tuple[EvaluationMetric, ...]:

    answer = normalize(content)

    answer_tokens = tokenize(content)
    expected_tokens = tokenize(case.expected_answer)

    coverage = 0.0
    relevance = 0.0
    conciseness = 0.0
    repetition_score = 0.0

    if answer_tokens and expected_tokens:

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
            coverage = (
                len(answer_tokens & expected_tokens)
                / len(expected_tokens)
            )

        relevance = (
            len(answer_tokens & expected_tokens)
            / len(answer_tokens)
        )

        response_length = len(answer.split())

        reference_length = len(
            normalize(case.expected_answer).split()
        )

        maximum_length = max(
            1, int(reference_length * 1.5)
        )

        length_score = min(
            1.0, maximum_length / response_length
        )

        conciseness = length_score * coverage

        words = answer.split()

        if len(words) >= 3:
            trigrams = [
                tuple(words[i:i + 3])
                for i in range(len(words) - 2)
            ]

            repetition_score = (
                len(set(trigrams)) / len(trigrams)
            )
        else:
            repetition_score = 1.0

    return (
        EvaluationMetric(
            name="information_coverage",
            score=coverage,
            weight=0.35,
            explanation="Required information retained",
        ),
        EvaluationMetric(
            name="reference_relevance",
            score=relevance,
            weight=0.25,
            explanation="Reference token precision",
        ),
        EvaluationMetric(
            name="conciseness",
            score=conciseness,
            weight=0.20,
            explanation="Length efficiency adjusted for coverage",
        ),
        EvaluationMetric(
            name="repetition_control",
            score=repetition_score,
            weight=0.20,
            explanation="Unique trigram ratio",
        ),
    )
