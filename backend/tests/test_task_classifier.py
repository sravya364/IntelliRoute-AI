import pytest

from backend.app.agents.classifier import (
    TaskType,
    classify_task,
)


@pytest.mark.parametrize(
    "prompt, expected",
    [
        (
            "Write a Python function to reverse a string",
            TaskType.CODING,
        ),
        (
            "Debug and fix this code",
            TaskType.CODING,
        ),
        (
            "Calculate the probability of an event",
            TaskType.REASONING,
        ),
        (
            "Solve this mathematical equation",
            TaskType.REASONING,
        ),
        (
            "Summarize this article",
            TaskType.SUMMARIZATION,
        ),
        (
            "Provide the key points of this document",
            TaskType.SUMMARIZATION,
        ),
        (
            "What is cloud computing?",
            TaskType.QUESTION_ANSWERING,
        ),
        (
            "Who invented Python?",
            TaskType.QUESTION_ANSWERING,
        ),
    ],
)
def test_task_classification(prompt, expected):
    result = classify_task(prompt)
    assert result.task_type == expected


def test_case_insensitive_classification():
    result = classify_task("SUMMARIZE THIS ARTICLE")
    assert result.task_type == TaskType.SUMMARIZATION


def test_matched_keywords():
    result = classify_task("Calculate the probability")
    assert "calculate" in result.matched_keywords
    assert "probability" in result.matched_keywords


def test_default_classification():
    result = classify_task("Hello")
    assert result.task_type == TaskType.QUESTION_ANSWERING
    assert result.matched_keywords == ()


def test_keyword_boundary():
    result = classify_task("What is a debugger?")
    assert result.task_type == TaskType.QUESTION_ANSWERING


def test_mixed_task_tie_breaking():
    result = classify_task("Debug and summarize")
    assert result.task_type == TaskType.CODING
