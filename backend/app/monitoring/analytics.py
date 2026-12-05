import json
from contextlib import closing

from backend.app.monitoring.database import get_connection


def get_analytics(simulated=None):
    condition = (
        "" if simulated is None
        else "WHERE simulated = ?"
    )
    parameters = (
        () if simulated is None
        else (int(simulated),)
    )

    with closing(get_connection()) as connection:
        summary = connection.execute(f"""
            SELECT
                COUNT(*) AS total_requests,
                SUM(CASE WHEN status = 'success'
                    THEN 1 ELSE 0 END) AS successful_requests,
                SUM(CASE WHEN status = 'failed'
                    THEN 1 ELSE 0 END) AS failed_requests,
                COALESCE(SUM(cost_usd), 0) AS total_cost,
                COALESCE(AVG(latency_ms), 0) AS average_latency,
                COALESCE(SUM(input_tokens), 0) AS input_tokens,
                COALESCE(SUM(output_tokens), 0) AS output_tokens
            FROM request_logs
            {condition}
        """, parameters).fetchone()

        models = connection.execute(f"""
            SELECT
                model,
                simulated,
                COUNT(*) AS requests,
                COALESCE(SUM(cost_usd), 0) AS total_cost,
                COALESCE(AVG(latency_ms), 0) AS average_latency,
                SUM(CASE WHEN status = 'success'
                    THEN 1 ELSE 0 END) AS successful_requests
            FROM request_logs
            {condition}
            GROUP BY model, simulated
            ORDER BY requests DESC, model
        """, parameters).fetchall()

    total = summary["total_requests"]
    successful = summary["successful_requests"] or 0
    failed = summary["failed_requests"] or 0

    model_usage = []

    for row in models:
        model_usage.append({
            "model": row["model"],
            "simulated": bool(row["simulated"]),
            "requests": row["requests"],
            "total_cost_usd": round(row["total_cost"], 8),
            "average_latency_ms": round(
                row["average_latency"], 2
            ),
            "success_rate": round(
                row["successful_requests"] / row["requests"] * 100, 2
            ),
        })

    return {
        "total_requests": total,
        "successful_requests": successful,
        "failed_requests": failed,
        "success_rate": round(
            successful / total * 100, 2
        ) if total else 0.0,
        "total_cost_usd": round(summary["total_cost"], 8),
        "average_latency_ms": round(
            summary["average_latency"], 2
        ),
        "total_input_tokens": summary["input_tokens"],
        "total_output_tokens": summary["output_tokens"],
        "total_tokens": (
            summary["input_tokens"] + summary["output_tokens"]
        ),
        "model_usage": model_usage,
        "recovery": get_recovery_analytics(simulated),
    }



def get_recovery_analytics(simulated=None):
    condition = (
        "" if simulated is None
        else "WHERE simulated = ?"
    )
    parameters = (
        () if simulated is None
        else (int(simulated),)
    )

    with closing(get_connection()) as connection:
        rows = connection.execute(f"""
            SELECT status, fallback_used,
                   latency_ms, attempts_json
            FROM request_logs
            {condition}
        """, parameters).fetchall()

    tracked_requests = 0
    fallback_requests = 0
    recovered_requests = 0
    unrecoverable_requests = 0
    provider_failures = 0
    provider_timeouts = 0
    total_attempts = 0
    recovery_latencies = []

    for row in rows:
        attempts = json.loads(row["attempts_json"])

        if not attempts:
            continue

        tracked_requests += 1
        total_attempts += len(attempts)

        for attempt in attempts:
            if attempt["status"] == "failed":
                provider_failures += 1

            elif attempt["status"] == "timeout":
                provider_timeouts += 1

        if row["fallback_used"]:
            fallback_requests += 1

            if row["status"] == "success":
                recovered_requests += 1
                recovery_latencies.append(row["latency_ms"])

            elif row["status"] == "failed":
                unrecoverable_requests += 1

    return {
        "tracked_requests": tracked_requests,
        "legacy_requests": len(rows) - tracked_requests,
        "fallback_requests": fallback_requests,
        "recovered_requests": recovered_requests,
        "unrecoverable_requests": unrecoverable_requests,
        "recovery_rate": round(
            recovered_requests / fallback_requests * 100, 2
        ) if fallback_requests else 0.0,
        "provider_failures": provider_failures,
        "provider_timeouts": provider_timeouts,
        "total_provider_attempts": total_attempts,
        "average_recovery_latency_ms": round(
            sum(recovery_latencies) / len(recovery_latencies), 2
        ) if recovery_latencies else 0.0,
    }
