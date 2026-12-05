from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict

from backend.app.versioning.registry import (
    register_version,
    evaluate_version,
    activate_version,
    get_active_version,
    list_versions,
    get_version_history,
    MIN_QUALITY,
    MIN_RELIABILITY,
    MAX_LATENCY_MS,
)

from backend.app.versioning.rollback import (
    rollback_version,
    check_degradation,
)


router = APIRouter(
    prefix="/api/v1/versioning",
    tags=["Model Version Management"],
)


ModelName = Literal[
    "intelliroute-lite",
    "intelliroute-balanced",
    "intelliroute-pro",
]


class RegisterRequest(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    model: ModelName
    version: str = Field(min_length=1, max_length=100)


class VersionRequest(RegisterRequest):
    pass


class EvaluationRequest(VersionRequest):

    quality: float = Field(ge=0, le=1)
    reliability: float = Field(ge=0, le=1)
    latency_ms: float = Field(ge=0, allow_inf_nan=False)


class RollbackRequest(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    model: ModelName

    reason: str = Field(
        default="Manual rollback requested",
        min_length=1,
        max_length=500,
    )


def execute_operation(operation, *args, **kwargs):

    try:
        return operation(*args, **kwargs)

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


@router.post("/register", status_code=201)
def register(request: RegisterRequest):

    return execute_operation(
        register_version,
        request.model,
        request.version,
        simulated=True,
    )


@router.post("/evaluate")
def evaluate(request: EvaluationRequest):

    return execute_operation(
        evaluate_version,
        request.model,
        request.version,
        request.quality,
        request.reliability,
        request.latency_ms,
    )


@router.post("/activate")
def activate(request: VersionRequest):

    from backend.app.providers.runtime import VERSIONED_PROVIDERS

    if (request.model, request.version) not in VERSIONED_PROVIDERS:
        raise HTTPException(
            status_code=409,
            detail="No runtime configuration for this model version",
        )


    return execute_operation(
        activate_version,
        request.model,
        request.version,
    )


@router.post("/rollback")
def rollback(request: RollbackRequest):

    return execute_operation(
        rollback_version,
        request.model,
        request.reason,
    )


@router.post("/check-degradation")
def degradation(request: EvaluationRequest):

    return execute_operation(
        check_degradation,
        request.model,
        request.version,
        request.quality,
        request.reliability,
        request.latency_ms,
    )


@router.get("/thresholds")
def thresholds():

    return {
        "minimum_quality": MIN_QUALITY,
        "minimum_reliability": MIN_RELIABILITY,
        "maximum_latency_ms": MAX_LATENCY_MS,
        "mode": "simulated",
    }


@router.get("/models/{model}/versions")
def versions(model: ModelName):

    return {
        "model": model,
        "versions": list_versions(model),
    }


@router.get("/models/{model}/active")
def active(model: ModelName):

    return {
        "model": model,
        "active_version": get_active_version(model),
    }


@router.get("/models/{model}/history")
def history(model: ModelName):

    return {
        "model": model,
        "events": get_version_history(model),
    }
