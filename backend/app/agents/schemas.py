from dataclasses import dataclass

from backend.app.agents.classifier import TaskType


@dataclass(frozen=True)
class AgentEvaluationCase:
    case_id: str
    task_type: TaskType
    prompt: str
    expected_answer: str
    difficulty: str
    required_keywords: tuple[str, ...] = ()
    expected_functions: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvaluationMetric:
    name: str
    score: float
    weight: float
    explanation: str


@dataclass(frozen=True)
class AgentEvaluationResult:
    case_id: str
    task_type: TaskType
    model: str
    metrics: tuple[EvaluationMetric, ...]
    overall_score: float
    passed: bool
    latency_ms: float
    cost_usd: float
    simulated: bool
