import math

from contextlib import closing

from backend.app.monitoring.database import get_connection
from backend.app.monitoring.schemas import current_timestamp

from backend.app.versioning.registry import (
    record_event,
    MIN_QUALITY,
    MIN_RELIABILITY,
    MAX_LATENCY_MS,
)


def perform_rollback(
    connection,
    model,
    active,
    reason,
    automatic=False,
):

    current = active["version"]
    previous = active["previous_version"]

    if not previous:
        raise ValueError("No previous version available")

    target = connection.execute("""
        SELECT status, simulated
        FROM model_versions
        WHERE model = ? AND version = ?
    """, (model, previous)).fetchone()

    source = connection.execute("""
        SELECT simulated
        FROM model_versions
        WHERE model = ? AND version = ?
    """, (model, current)).fetchone()

    if target is None or target["status"] != "approved":
        raise ValueError("Rollback target is not approved")

    if source is None:
        raise ValueError("Current version record missing")

    if source["simulated"] != target["simulated"]:
        raise ValueError("Cannot mix real and simulated versions")

    connection.execute("""
        UPDATE active_model_versions
        SET version = ?,
            previous_version = NULL,
            activated_at = ?
        WHERE model = ?
    """, (
        previous,
        current_timestamp(),
        model,
    ))

    if automatic:

        connection.execute("""
            UPDATE model_versions
            SET status = 'rejected'
            WHERE model = ? AND version = ?
        """, (model, current))

    action = (
        "automatic_rollback"
        if automatic
        else "manual_rollback"
    )

    record_event(
        connection,
        model,
        previous,
        action,
        reason,
        current,
    )

    return {
        "model": model,
        "rolled_back": True,
        "from_version": current,
        "to_version": previous,
        "action": action,
        "reason": reason,
    }


def rollback_version(model, reason="Manual rollback requested"):

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            active = connection.execute("""
                SELECT * FROM active_model_versions
                WHERE model = ?
            """, (model,)).fetchone()

            if active is None:
                raise ValueError("No active version")

            return perform_rollback(
                connection,
                model,
                active,
                reason,
            )


def check_degradation(
    model,
    version,
    quality,
    reliability,
    latency_ms,
    expected_activation=None,
):

    values = (quality, reliability, latency_ms)

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Metrics must be finite")

    if not 0 <= quality <= 1:
        raise ValueError("Invalid quality score")

    if not 0 <= reliability <= 1:
        raise ValueError("Invalid reliability score")

    if latency_ms < 0:
        raise ValueError("Invalid latency")

    violations = []

    if quality < MIN_QUALITY:
        violations.append("Quality below threshold")

    if reliability < MIN_RELIABILITY:
        violations.append("Reliability below threshold")

    if latency_ms > MAX_LATENCY_MS:
        violations.append("Latency above threshold")

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            active = connection.execute("""
                SELECT * FROM active_model_versions
                WHERE model = ?
            """, (model,)).fetchone()

            if active is None:
                raise ValueError("No active version")

            if expected_activation is not None and (
                active["version"] != version
                or active["activated_at"] != expected_activation
            ):
                return {
                    "model": model,
                    "version": version,
                    "status": "stale_observation",
                    "degraded": False,
                    "rolled_back": False,
                    "violations": [],
                }

            if active["version"] != version:
                raise ValueError("Observation is for an inactive version")

            if not violations:

                return {
                    "model": model,
                    "version": version,
                    "degraded": False,
                    "rolled_back": False,
                    "violations": [],
                }

            reason = "; ".join(violations)

            record_event(
                connection,
                model,
                version,
                "degradation_detected",
                reason,
            )

            if not active["previous_version"]:

                return {
                    "model": model,
                    "version": version,
                    "degraded": True,
                    "rolled_back": False,
                    "violations": violations,
                    "reason": "No previous version available",
                }

            result = perform_rollback(
                connection,
                model,
                active,
                reason,
                automatic=True,
            )

            result["degraded"] = True
            result["violations"] = violations

            return result
