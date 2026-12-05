from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.monitoring.database import save_request_log
from backend.app.monitoring.schemas import (
    RequestLog,
    create_request_id,
    current_timestamp,
)


client = TestClient(app)


def create_log(simulated, latency, cost):
    save_request_log(
        RequestLog(
            request_id=create_request_id(),
            timestamp=current_timestamp(),
            model="intelliroute-lite",
            complexity="simple",
            input_tokens=10,
            output_tokens=20,
            cost_usd=cost,
            latency_ms=latency,
            status="success",
            simulated=simulated,
        )
    )


def test_mixed_database_analytics():

    create_log(True, 200, 0.001)
    create_log(False, 1500, 0.0)

    simulated = client.get(
        "/api/v1/monitoring/analytics?mode=simulated"
    ).json()

    real = client.get(
        "/api/v1/monitoring/analytics?mode=real"
    ).json()

    combined = client.get(
        "/api/v1/monitoring/analytics?mode=all"
    ).json()

    assert simulated["total_requests"] == 1
    assert real["total_requests"] == 1
    assert combined["total_requests"] == 2

    assert simulated["average_latency_ms"] == 200
    assert real["average_latency_ms"] == 1500

    assert simulated["total_cost_usd"] == 0.001
    assert real["total_cost_usd"] == 0.0

    assert simulated["model_usage"][0]["simulated"] is True
    assert real["model_usage"][0]["simulated"] is False
