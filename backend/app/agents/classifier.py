import re

from enum import Enum
from dataclasses import dataclass


class TaskType(str, Enum):
    CODING = "coding"
    REASONING = "reasoning"
    SUMMARIZATION = "summarization"
    QUESTION_ANSWERING = "question_answering"


@dataclass(frozen=True)
class TaskClassification:
    task_type: TaskType
    reason: str
    matched_keywords: tuple[str, ...]


TASK_KEYWORDS = {
    TaskType.CODING: (
        "write code",
        "write a program",
        "write a function",
        "python function",
        "debug",
        "implement",
        "fix this code",
        "generate code",
        "refactor",
        "coding",
    ),
    TaskType.SUMMARIZATION: (
        "summarize",
        "summarise",
        "summary",
        "key points",
        "condense",
        "brief overview",
    ),
    TaskType.REASONING: (
        "calculate",
        "solve",
        "probability",
        "logical reasoning",
        "deduce",
        "prove",
        "derive",
        "evaluate the expression",
    ),
}


def classify_task(prompt: str) -> TaskClassification:
    normalized = " ".join(
        re.findall(r"\w+", prompt.lower())
    )

    scores = {}

    for task_type, keywords in TASK_KEYWORDS.items():
        matched = tuple(
            keyword
            for keyword in keywords
            if re.search(
                r"\b" + re.escape(keyword) + r"\b",
                normalized,
            )
        )

        if matched:
            scores[task_type] = matched

    if not scores:
        return TaskClassification(
            task_type=TaskType.QUESTION_ANSWERING,
            reason="Default question-answering task",
            matched_keywords=(),
        )

    selected = max(
        scores,
        key=lambda task: len(scores[task]),
    )

    return TaskClassification(
        task_type=selected,
        reason=f"Detected {selected.value} task",
        matched_keywords=scores[selected],
    )
