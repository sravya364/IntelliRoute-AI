from fastapi import FastAPI
from backend.app.core.config import settings


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Intelligent Multi-LLM Gateway with LLMOps, "
        "Auto-Routing and Agent Evaluations"
    )
)


@app.get("/")
async def root():
    return {
        "project": settings.app_name,
        "version": settings.app_version,
        "message": "Welcome to IntelliRoute AI",
        "modules": [
            "LLMOps",
            "Auto-Routing",
            "Agent Evaluations"
        ]
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
        "provider_mode": settings.provider_mode
    }

from backend.app.api.generation import router as generation_router

app.include_router(generation_router)

from backend.app.monitoring.database import initialize_database
from backend.app.api.monitoring import router as monitoring_router

initialize_database()
app.include_router(monitoring_router)


from backend.app.api.agents import router as agents_router

app.include_router(agents_router)


from backend.app.api.routing import router as routing_router

app.include_router(routing_router)


from backend.app.api.versioning import router as versioning_router

app.include_router(versioning_router)
