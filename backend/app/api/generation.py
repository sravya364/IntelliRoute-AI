from dataclasses import asdict

from fastapi import APIRouter
from pydantic import BaseModel, Field, ConfigDict

from backend.app.routing.router import route_prompt
from backend.app.providers.mock import PROVIDERS


router = APIRouter(prefix="/api/v1", tags=["Generation"])


class GenerateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    prompt: str = Field(min_length=1, max_length=20000)


@router.post("/generate")
async def generate(request: GenerateRequest):
    decision = route_prompt(request.prompt)

    provider = PROVIDERS[decision.model]

    response = await provider.generate(request.prompt)

    return {
        "routing": asdict(decision),
        "response": asdict(response)
    }


@router.get("/models")
async def list_models():
    return {
        "mode": "mock",
        "models": list(PROVIDERS.keys())
    }
