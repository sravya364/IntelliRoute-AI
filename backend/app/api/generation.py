from backend.app.routing.policies import RoutingStrategy
from fastapi import APIRouter
from pydantic import BaseModel, Field, ConfigDict

from backend.app.providers.factory import get_providers
from backend.app.core.config import settings
from backend.app.services.generation import generate_response


router = APIRouter(prefix="/api/v1", tags=["Generation"])


class GenerateRequest(BaseModel):

    strategy: RoutingStrategy | None = None

    model_config = ConfigDict(str_strip_whitespace=True)

    prompt: str = Field(min_length=1, max_length=20000)


@router.post("/generate")
async def generate(request: GenerateRequest):
    return await generate_response(request.prompt, request.strategy)


@router.get("/models")
async def list_models():
    return {
        "mode": settings.provider_mode,
        "models": list(get_providers().keys())
    }
