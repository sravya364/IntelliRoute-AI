import pytest

from backend.app.routing.router import route_prompt


@pytest.mark.parametrize(
    "prompt, expected_model, expected_complexity",
    [
        (
            "What is Python?",
            "intelliroute-lite",
            "simple"
        ),
        (
            "Explain machine learning with examples",
            "intelliroute-balanced",
            "moderate"
        ),
        (
            "Analyze and optimize a distributed system",
            "intelliroute-pro",
            "complex"
        ),
    ]
)
def test_routing(prompt, expected_model, expected_complexity):
    result = route_prompt(prompt)

    assert result.model == expected_model
    assert result.complexity == expected_complexity
    assert result.reason


def test_long_prompt():
    prompt = "word " * 100

    result = route_prompt(prompt)

    assert result.model == "intelliroute-pro"


def test_case_insensitive_routing():
    result = route_prompt("ANALYZE THIS SYSTEM")

    assert result.model == "intelliroute-pro"
