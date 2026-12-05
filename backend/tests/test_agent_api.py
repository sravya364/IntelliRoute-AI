from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api import agents
from backend.app.agents.dataset import load_agent_cases
from backend.app.agents.benchmark import summarize_results


client = TestClient(app)

BASE = "/api/v1/agents"


def test_dataset_loader():
    cases = load_agent_cases()

    assert len(cases) == 24
    assert len({case.case_id for case in cases}) == 24


def test_dataset_endpoint():
    response = client.get(f"{BASE}/dataset")

    assert response.status_code == 200

    data = response.json()

    assert data["total_cases"] == 24
    assert len(data["task_distribution"]) == 4
    assert all(
        count == 6
        for count in data["task_distribution"].values()
    )


def test_benchmark_endpoint():
    response = client.get(f"{BASE}/benchmark")

    assert response.status_code == 200

    data = response.json()

    assert data["benchmark_mode"] == "simulated"
    assert data["total_models"] == 3
    assert len(data["results"]) == 72


def test_analytics_endpoint():
    response = client.get(f"{BASE}/analytics")

    assert response.status_code == 200

    data = response.json()

    assert data["summary"]["total_evaluations"] == 72
    assert data["summary"]["completed_evaluations"] == 72
    assert len(data["model_summaries"]) == 3
    assert len(data["task_summaries"]) == 4
    assert len(data["model_task_summaries"]) == 12


def test_model_performance():
    response = client.get(
        f"{BASE}/models/intelliroute-lite"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["performance"]["total_evaluations"] == 24
    assert len(data["task_performance"]) == 4


def test_unknown_model():
    response = client.get(
        f"{BASE}/models/unknown-model"
    )

    assert response.status_code == 404


def test_missing_report(monkeypatch, tmp_path):
    monkeypatch.setattr(
        agents, "REPORT_PATH",
        tmp_path / "missing.json"
    )

    response = client.get(f"{BASE}/benchmark")

    assert response.status_code == 404


def test_corrupted_report(monkeypatch, tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("invalid json", encoding="utf-8")

    monkeypatch.setattr(agents, "REPORT_PATH", path)

    response = client.get(f"{BASE}/benchmark")

    assert response.status_code == 500


def test_empty_benchmark_summary():
    summary = summarize_results([])

    assert summary["total_evaluations"] == 0
    assert summary["pass_rate"] == 0.0
    assert summary["average_quality_score"] is None


def test_failed_benchmark_summary():
    summary = summarize_results([
        {
            "status": "failed",
            "passed": False,
        }
    ])

    assert summary["failed_evaluations"] == 1
    assert summary["completed_evaluations"] == 0
    assert summary["pass_rate"] == 0.0
