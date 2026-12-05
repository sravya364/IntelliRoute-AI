from typing import Literal

from fastapi import APIRouter, Query

from backend.app.core.config import settings
from backend.app.monitoring.database import get_request_logs
from backend.app.monitoring.analytics import get_analytics


router = APIRouter(
    prefix="/api/v1/monitoring",
    tags=["LLMOps Monitoring"]
)


@router.get("/logs")
def request_logs(
    limit: int = Query(default=100, ge=1, le=1000),
    mode: Literal["current", "simulated", "real", "all"] = "current",
):
    selected_mode = mode

    if mode == "current":
        selected_mode = (
            "simulated"
            if settings.provider_mode == "mock"
            else "real"
        )

    simulated = {
        "simulated": True,
        "real": False,
        "all": None,
    }[selected_mode]

    logs = get_request_logs(limit, simulated)

    return {
        "count": len(logs),
        "mode": selected_mode,
        "logs": logs,
    }


@router.get("/analytics")
def analytics(
    mode: Literal["current", "simulated", "real", "all"] = "current"
):
    selected_mode = mode

    if mode == "current":
        selected_mode = (
            "simulated"
            if settings.provider_mode == "mock"
            else "real"
        )

    simulated = {
        "simulated": True,
        "real": False,
        "all": None,
    }[selected_mode]

    return {
        **get_analytics(simulated),
        "analytics_mode": selected_mode,
    }
