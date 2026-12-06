import json

from collections import defaultdict
from contextlib import closing
from dataclasses import replace

from backend.app.monitoring.database import get_connection
from backend.app.routing.profiles import load_model_profiles


MIN_LIVE_ATTEMPTS = 5


def get_provider_statistics(simulated=True):

    statistics = defaultdict(
        lambda: {
            "attempts": 0,
            "successes": 0,
            "failures": 0,
            "timeouts": 0,
            "successful_latency": [],
        }
    )

    with closing(get_connection()) as connection:

        rows = connection.execute(
            """
            SELECT attempts_json
            FROM request_logs
            WHERE simulated = ?
            """,
            (int(simulated),),
        ).fetchall()

    for row in rows:

        attempts = json.loads(row["attempts_json"])

        for attempt in attempts:

            model = attempt["model"]
            status = attempt["status"]

            if status not in {
                "success", "failed", "timeout"
            }:
                continue

            record = statistics[model]

            record["attempts"] += 1

            if status == "success":

                record["successes"] += 1

                record["successful_latency"].append(
                    attempt["latency_ms"]
                )

            elif status == "timeout":

                record["timeouts"] += 1

            else:

                record["failures"] += 1

    results = {}

    for model, record in statistics.items():

        latencies = record["successful_latency"]

        results[model] = {
            "attempts": record["attempts"],
            "successes": record["successes"],
            "failures": record["failures"],
            "timeouts": record["timeouts"],
            "reliability": (
                record["successes"] / record["attempts"]
            ),
            "average_latency_ms": (
                sum(latencies) / len(latencies)
                if latencies else None
            ),
        }

    return results


def load_adaptive_profiles(task_type=None, mode="simulated"):

    profiles = (
        load_model_profiles(task_type)
        if mode == "simulated"
        else load_model_profiles(task_type, mode=mode)
    )

    statistics = get_provider_statistics(
        simulated=(mode == "simulated")
    )

    updated_profiles = []

    for profile in profiles:

        live = statistics.get(profile.model)

        if not live or live["attempts"] < MIN_LIVE_ATTEMPTS:

            updated_profiles.append(profile)
            continue

        latency = live["average_latency_ms"]

        updated_profiles.append(
            replace(
                profile,
                reliability=live["reliability"],
                latency_ms=(
                    latency
                    if latency is not None
                    else profile.latency_ms
                ),
            )
        )

    return updated_profiles
