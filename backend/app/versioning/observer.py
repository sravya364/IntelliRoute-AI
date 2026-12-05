import logging

from backend.app.versioning.monitor import monitor_active_version

logger = logging.getLogger(__name__)


def monitor_provider_attempts(attempts):

    results = []

    models = {
        attempt["model"]
        for attempt in attempts
        if attempt.get("version") is not None
    }

    for model in sorted(models):

        try:
            result = monitor_active_version(model)
            results.append({"model": model, **result})

        except Exception:
            logger.exception(
                "Runtime monitoring failed for %s", model
            )

            results.append({
                "model": model,
                "status": "monitoring_error",
            })

    return results
