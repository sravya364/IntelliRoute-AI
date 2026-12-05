from contextlib import closing

from backend.app.monitoring.database import get_connection


def initialize_version_registry():

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            connection.execute("""
                CREATE TABLE IF NOT EXISTS model_versions (
                    model TEXT NOT NULL,
                    version TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK(status IN (
                            'candidate',
                            'approved',
                            'rejected'
                        )),
                    quality REAL CHECK(quality BETWEEN 0 AND 1),
                    reliability REAL CHECK(reliability BETWEEN 0 AND 1),
                    latency_ms REAL CHECK(latency_ms >= 0),
                    simulated INTEGER NOT NULL
                        CHECK(simulated IN (0, 1)),
                    created_at TEXT NOT NULL,
                    evaluated_at TEXT,
                    PRIMARY KEY (model, version)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS active_model_versions (
                    model TEXT PRIMARY KEY,
                    version TEXT NOT NULL,
                    previous_version TEXT,
                    activated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS version_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model TEXT NOT NULL,
                    version TEXT NOT NULL,
                    previous_version TEXT,
                    action TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_version_events_model
                ON version_events(model, event_id)
            """)
