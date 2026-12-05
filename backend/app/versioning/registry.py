import math

from contextlib import closing

from backend.app.monitoring.database import get_connection
from backend.app.monitoring.schemas import current_timestamp


MIN_QUALITY = 0.70
MIN_RELIABILITY = 0.95
MAX_LATENCY_MS = 2000.0


def record_event(
    connection,
    model,
    version,
    action,
    reason,
    previous_version=None,
):

    connection.execute("""
        INSERT INTO version_events (
            model, version, previous_version,
            action, reason, timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        model,
        version,
        previous_version,
        action,
        reason,
        current_timestamp(),
    ))


def register_version(model, version, simulated=True):

    model = model.strip()
    version = version.strip()

    if not model or not version:
        raise ValueError("Model and version are required")

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            existing = connection.execute("""
                SELECT 1 FROM model_versions
                WHERE model = ? AND version = ?
            """, (model, version)).fetchone()

            if existing:
                raise ValueError("Version already exists")

            connection.execute("""
                INSERT INTO model_versions (
                    model, version, status,
                    simulated, created_at
                )
                VALUES (?, ?, 'candidate', ?, ?)
            """, (
                model,
                version,
                int(simulated),
                current_timestamp(),
            ))

            record_event(
                connection,
                model,
                version,
                "registered",
                "New candidate version registered",
            )

    return get_version(model, version)


def get_version(model, version):

    with closing(get_connection()) as connection:

        row = connection.execute("""
            SELECT * FROM model_versions
            WHERE model = ? AND version = ?
        """, (model, version)).fetchone()

    if row is None:
        raise ValueError("Model version not found")

    result = dict(row)
    result["simulated"] = bool(result["simulated"])

    return result


def list_versions(model):

    with closing(get_connection()) as connection:

        rows = connection.execute("""
            SELECT * FROM model_versions
            WHERE model = ?
            ORDER BY created_at DESC, version DESC
        """, (model,)).fetchall()

    results = []

    for row in rows:

        item = dict(row)
        item["simulated"] = bool(item["simulated"])
        results.append(item)

    return results


def evaluate_version(
    model,
    version,
    quality,
    reliability,
    latency_ms,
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

    passed = (
        quality >= MIN_QUALITY
        and reliability >= MIN_RELIABILITY
        and latency_ms <= MAX_LATENCY_MS
    )

    status = "approved" if passed else "rejected"

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            row = connection.execute("""
                SELECT status FROM model_versions
                WHERE model = ? AND version = ?
            """, (model, version)).fetchone()

            if row is None:
                raise ValueError("Model version not found")

            if row["status"] != "candidate":
                raise ValueError("Only candidates can be evaluated")

            connection.execute("""
                UPDATE model_versions
                SET status = ?,
                    quality = ?,
                    reliability = ?,
                    latency_ms = ?,
                    evaluated_at = ?
                WHERE model = ? AND version = ?
            """, (
                status,
                quality,
                reliability,
                latency_ms,
                current_timestamp(),
                model,
                version,
            ))

            record_event(
                connection,
                model,
                version,
                status,
                "Evaluation thresholds passed"
                if passed
                else "Evaluation thresholds failed",
            )

    return get_version(model, version)


def get_active_version(model):

    with closing(get_connection()) as connection:

        row = connection.execute("""
            SELECT * FROM active_model_versions
            WHERE model = ?
        """, (model,)).fetchone()

    return dict(row) if row else None


def activate_version(model, version):

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            candidate = connection.execute("""
                SELECT status, simulated
                FROM model_versions
                WHERE model = ? AND version = ?
            """, (model, version)).fetchone()

            if candidate is None:
                raise ValueError("Model version not found")

            if candidate["status"] != "approved":
                raise ValueError("Only approved versions can be activated")

            active = connection.execute("""
                SELECT version FROM active_model_versions
                WHERE model = ?
            """, (model,)).fetchone()

            previous = active["version"] if active else None

            if previous == version:
                raise ValueError("Version is already active")

            if previous is not None:

                old = connection.execute("""
                    SELECT simulated FROM model_versions
                    WHERE model = ? AND version = ?
                """, (model, previous)).fetchone()

                if old is None:
                    raise ValueError("Active version record missing")

                if old["simulated"] != candidate["simulated"]:
                    raise ValueError("Cannot mix real and simulated versions")

            connection.execute("""
                INSERT INTO active_model_versions (
                    model, version,
                    previous_version, activated_at
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(model) DO UPDATE SET
                    version = excluded.version,
                    previous_version = excluded.previous_version,
                    activated_at = excluded.activated_at
            """, (
                model,
                version,
                previous,
                current_timestamp(),
            ))

            record_event(
                connection,
                model,
                version,
                "activated",
                "Approved version activated",
                previous,
            )

    return get_active_version(model)


def get_version_history(model):

    with closing(get_connection()) as connection:

        rows = connection.execute("""
            SELECT * FROM version_events
            WHERE model = ?
            ORDER BY event_id DESC
        """, (model,)).fetchall()

    return [dict(row) for row in rows]
