from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    prompt: str
    expected_answer: str
    category: str
    difficulty: str
    required_keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvaluationResult:
    case_id: str
    model: str
    correctness_score: float
    relevance_score: float
    completeness_score: float
    overall_score: float
    passed: bool
    latency_ms: float
    cost_usd: float
    simulated: bool
