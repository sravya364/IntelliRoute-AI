import ast
import re

from backend.app.agents.schemas import (
    AgentEvaluationCase,
    EvaluationMetric,
)


def extract_code(content: str) -> str:
    blocks = re.findall(
        r"```(?:python|py)?[ \t]*\r?\n(.*?)```",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )

    if blocks:
        return "\n\n".join(blocks).strip()

    return content.strip()


def evaluate_coding(
    case: AgentEvaluationCase,
    content: str,
) -> tuple[EvaluationMetric, ...]:

    code = extract_code(content)

    syntax_score = 0.0
    function_score = 0.0
    keyword_score = 0.0
    detected_functions = set()

    try:
        if not code:
            raise ValueError("Empty code")

        if len(code) > 20000:
            raise ValueError("Code exceeds evaluation limit")

        tree = ast.parse(code)

        if not tree.body:
            raise ValueError("No Python statements found")

        syntax_score = 1.0

        detected_functions = {
            node.name
            for node in ast.walk(tree)
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            )
        }

    except (SyntaxError, ValueError, RecursionError):
        syntax_score = 0.0

    if syntax_score == 1.0:

        if case.expected_functions:
            expected = set(case.expected_functions)

            function_score = (
                len(expected & detected_functions)
                / len(expected)
            )
        else:
            function_score = 1.0

        if case.required_keywords:
            normalized_code = code.lower()

            matched = sum(
                bool(re.search(
                    r"\b" + re.escape(keyword.lower()) + r"\b",
                    normalized_code,
                ))
                for keyword in case.required_keywords
            )

            keyword_score = (
                matched / len(case.required_keywords)
            )
        else:
            keyword_score = 1.0

    return (
        EvaluationMetric(
            name="syntax_validity",
            score=syntax_score,
            weight=0.40,
            explanation=(
                "Python AST parsing successful"
                if syntax_score
                else "Invalid or unsupported Python code"
            ),
        ),
        EvaluationMetric(
            name="function_coverage",
            score=function_score,
            weight=0.35,
            explanation=(
                f"Detected functions: "
                f"{sorted(detected_functions)}"
            ),
        ),
        EvaluationMetric(
            name="keyword_coverage",
            score=keyword_score,
            weight=0.25,
            explanation="Required coding concepts matched",
        ),
    )
