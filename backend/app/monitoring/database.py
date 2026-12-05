import sqlite3
from pathlib import Path
from dataclasses import asdict
from contextlib import closing

from backend.app.monitoring.schemas import RequestLog


ROOT_DIR = Path(__file__).resolve().parents[3]
DB_PATH = ROOT_DIR / "intelliroute.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with closing(get_connection()) as connection:
        with connection:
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


def save_request_log(log: RequestLog):
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                INSERT INTO request_logs (
                    request_id, timestamp, model,
                    complexity, input_tokens,
                    output_tokens, cost_usd,
                    latency_ms, status,
                    simulated, error
                )
                VALUES (
                    :request_id, :timestamp, :model,
                    :complexity, :input_tokens,
                    :output_tokens, :cost_usd,
                    :latency_ms, :status,
                    :simulated, :error
                )
            """, asdict(log))


def get_request_logs(limit: int = 100):
    with closing(get_connection()) as connection:
        rows = connection.execute("""
            SELECT * FROM request_logs
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,)).fetchall()

        results = []

        for row in rows:
            record = dict(row)
            record["simulated"] = bool(record["simulated"])
            results.append(record)

        return results
