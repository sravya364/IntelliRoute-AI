from fastapi import APIRouter, HTTPException
from backend.app.core.config import settings

from pydantic import BaseModel, Field, ConfigDict

from backend.app.routing.decision import explain_routing
from backend.app.routing.policies import (
    RoutingStrategy,
    ROUTING_POLICIES,
)
from backend.app.routing.adaptive import (
    get_provider_statistics,
)

from dataclasses import asdict


router = APIRouter(
    prefix="/api/v1/routing",
    tags=["Intelligent Routing"],
)


class RoutingRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    prompt: str = Field(
        min_length=1,
        max_length=20000,
    )

    strategy: RoutingStrategy = (
        RoutingStrategy.BALANCED
    )


@router.post("/recommend")
def recommend_model(request: RoutingRequest):

    try:
        return explain_routing(
            request.prompt,
            request.strategy,
        )

    except (ValueError, OSError, KeyError):
        raise HTTPException(
            status_code=503,
            detail="Routing profiles unavailable",
        )


@router.get("/strategies")
def get_strategies():

    return {
        strategy.value: asdict(weights)
        for strategy, weights
        in ROUTING_POLICIES.items()
    }


@router.get("/provider-statistics")
def get_statistics():

    simulated = settings.provider_mode == "mock"

    return {
        "simulated": simulated,
        "providers": get_provider_statistics(
            simulated=simulated
        ),
    }
