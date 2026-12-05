import os
import json
import sqlite3

from pathlib import Path
from dataclasses import asdict
from contextlib import closing

from backend.app.monitoring.schemas import RequestLog


ROOT_DIR = Path(__file__).resolve().parents[3]
DB_PATH = Path(
    os.environ.get(
        "DATABASE_PATH",
        str(ROOT_DIR / "intelliroute.db"),
    )
)


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            connection.execute("""
                CREATE TABLE IF NOT EXISTS request_logs (
                    request_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    model TEXT NOT NULL,
                    complexity TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    cost_usd REAL NOT NULL,
                    latency_ms REAL NOT NULL,
                    status TEXT NOT NULL,
                    simulated INTEGER NOT NULL,
                    error TEXT
                )
            """)

            existing_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(request_logs)"
                )
            }

            new_columns = {
                "primary_model": "TEXT",
                "fallback_used": "INTEGER NOT NULL DEFAULT 0",
                "attempt_count": "INTEGER NOT NULL DEFAULT 1",
                "attempts_json": "TEXT NOT NULL DEFAULT '[]'",
            }

            for name, definition in new_columns.items():
                if name not in existing_columns:
                    connection.execute(
                        f"ALTER TABLE request_logs "
                        f"ADD COLUMN {name} {definition}"
                    )


    from backend.app.versioning.database import initialize_version_registry

    initialize_version_registry()


def save_request_log(log: RequestLog):
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                INSERT INTO request_logs (
                    request_id, timestamp, model,
                    complexity, input_tokens,
                    output_tokens, cost_usd,
                    latency_ms, status,
                    simulated, error,
                    primary_model, fallback_used,
                    attempt_count, attempts_json
                )
                VALUES (
                    :request_id, :timestamp, :model,
                    :complexity, :input_tokens,
                    :output_tokens, :cost_usd,
                    :latency_ms, :status,
                    :simulated, :error,
                    :primary_model, :fallback_used,
                    :attempt_count, :attempts_json
                )
            """, asdict(log))


def get_request_logs(limit: int = 100, simulated=None):
    condition = (
        "" if simulated is None
        else "WHERE simulated = ?"
    )

    parameters = (
        (limit,) if simulated is None
        else (int(simulated), limit)
    )

    with closing(get_connection()) as connection:
        rows = connection.execute(f"""
            SELECT * FROM request_logs
            {condition}
            ORDER BY timestamp DESC
            LIMIT ?
        """, parameters).fetchall()

        results = []

        for row in rows:
            record = dict(row)

            record["simulated"] = bool(record["simulated"])
            record["fallback_used"] = bool(
                record["fallback_used"]
            )

            record["attempts"] = json.loads(
                record.pop("attempts_json")
            )

            results.append(record)

        return results
