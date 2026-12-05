import json

from contextlib import closing

from backend.app.monitoring.database import get_connection
from backend.app.versioning.registry import get_active_version
from backend.app.versioning.rollback import check_degradation

MIN_OBSERVATIONS = 5
OBSERVATION_WINDOW = 10


def monitor_active_version(model):

    active = get_active_version(model)

    if active is None:
        return {"status": "no_active_version"}

    version = active["version"]

    with closing(get_connection()) as connection:

        rows = connection.execute("""
            SELECT attempts_json
            FROM request_logs
            WHERE simulated = 1
              AND timestamp >= ?
            ORDER BY timestamp DESC
        """, (active["activated_at"],)).fetchall()

    observations = []

    for row in rows:

        attempts = json.loads(row["attempts_json"])

        for attempt in reversed(attempts):

            if (
                attempt["model"] == model
                and attempt.get("version") == version
                and attempt.get("activated_at") == active["activated_at"]
            ):
                observations.append(attempt)

            if len(observations) >= OBSERVATION_WINDOW:
                break

        if len(observations) >= OBSERVATION_WINDOW:
            break

    count = len(observations)

    if count < MIN_OBSERVATIONS:
        return {
            "status": "insufficient_observations",
            "model": model,
            "version": version,
            "observations": count,
        }

    successful = [
        attempt for attempt in observations
        if attempt["status"] == "success"
    ]

    reliability = len(successful) / count

    latency = (
        sum(a["latency_ms"] for a in successful)
        / len(successful)
        if successful else 0.0
    )

    with closing(get_connection()) as connection:

        record = connection.execute("""
            SELECT quality, simulated
            FROM model_versions
            WHERE model = ? AND version = ?
        """, (model, version)).fetchone()

    if record is None or not record["simulated"]:
        return {"status": "unsupported_runtime"}

    if record["quality"] is None:
        return {"status": "missing_quality_baseline"}

    result = check_degradation(
        model=model,
        version=version,
        quality=record["quality"],
        reliability=reliability,
        latency_ms=latency,
        expected_activation=active["activated_at"],
    )

    return {
        "status": "evaluated",
        "observations": count,
        "observed_reliability": reliability,
        "observed_latency_ms": latency,
        "baseline_quality": record["quality"],
        **result,
    }
