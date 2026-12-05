from fastapi import APIRouter, Query

from backend.app.monitoring.database import get_request_logs


router = APIRouter(
    prefix="/api/v1/monitoring",
    tags=["LLMOps Monitoring"]
)


@router.get("/logs")
def request_logs(
    limit: int = Query(default=100, ge=1, le=1000)
):
    logs = get_request_logs(limit)

    return {
        "count": len(logs),
        "logs": logs
    }

from backend.app.monitoring.analytics import get_analytics


@router.get("/analytics")
def analytics():
    return get_analytics()
