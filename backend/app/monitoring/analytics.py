from contextlib import closing

from backend.app.monitoring.database import get_connection


def get_analytics():
    with closing(get_connection()) as connection:
        summary = connection.execute("""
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
        """).fetchone()

        models = connection.execute("""
            SELECT
                model,
                simulated,
                COUNT(*) AS requests,
                COALESCE(SUM(cost_usd), 0) AS total_cost,
                COALESCE(AVG(latency_ms), 0) AS average_latency,
                SUM(CASE WHEN status = 'success'
                    THEN 1 ELSE 0 END) AS successful_requests
            FROM request_logs
            GROUP BY model, simulated
            ORDER BY requests DESC, model
        """).fetchall()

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
    }
