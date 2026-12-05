import asyncio
import pytest

from unittest.mock import AsyncMock

from backend.app.providers.mock import PROVIDERS
from backend.app.routing import recovery
from backend.app.routing.recovery import generate_with_fallback
from backend.app.routing.recovery_schemas import AllProvidersFailedError
from backend.app.routing.fallback import get_fallback_chain


@pytest.mark.asyncio
async def test_primary_provider_success():
    result = await generate_with_fallback(
        "What is Python?",
        "intelliroute-lite",
    )

    assert result.selected_model == "intelliroute-lite"
    assert result.fallback_used is False
    assert len(result.attempts) == 1


@pytest.mark.asyncio
async def test_first_fallback_success(monkeypatch):
    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        AsyncMock(side_effect=RuntimeError("Provider failed")),
    )

    result = await generate_with_fallback(
        "What is Python?",
        "intelliroute-lite",
    )

    assert result.selected_model == "intelliroute-balanced"
    assert result.fallback_used is True
    assert len(result.attempts) == 2
    assert result.attempts[0].status == "failed"
    assert result.attempts[1].status == "success"


@pytest.mark.asyncio
async def test_second_fallback_success(monkeypatch):
    for model in ["intelliroute-lite", "intelliroute-balanced"]:
        monkeypatch.setattr(
            PROVIDERS[model],
            "generate",
            AsyncMock(side_effect=RuntimeError("Provider failed")),
        )

    result = await generate_with_fallback(
        "What is Python?",
        "intelliroute-lite",
    )

    assert result.selected_model == "intelliroute-pro"
    assert result.fallback_used is True
    assert len(result.attempts) == 3


@pytest.mark.asyncio
async def test_all_providers_fail(monkeypatch):
    for provider in PROVIDERS.values():
        monkeypatch.setattr(
            provider,
            "generate",
            AsyncMock(side_effect=RuntimeError("Provider failed")),
        )

    with pytest.raises(AllProvidersFailedError) as exc:
        await generate_with_fallback(
            "What is Python?",
            "intelliroute-lite",
        )

    assert len(exc.value.attempts) == 3
    assert all(
        attempt.status == "failed"
        for attempt in exc.value.attempts
    )


@pytest.mark.asyncio
async def test_provider_timeout(monkeypatch):
    async def slow_provider(prompt):
        await asyncio.sleep(5)

    monkeypatch.setattr(
        recovery,
        "PROVIDER_TIMEOUT_SECONDS",
        0.05,
    )

    monkeypatch.setattr(
        PROVIDERS["intelliroute-lite"],
        "generate",
        slow_provider,
    )

    original_generate = PROVIDERS["intelliroute-balanced"].generate

    response = await original_generate("What is Python?")

    monkeypatch.setattr(
        PROVIDERS["intelliroute-balanced"],
        "generate",
        AsyncMock(return_value=response),
    )

    result = await generate_with_fallback(
        "What is Python?",
        "intelliroute-lite",
    )

    assert result.attempts[0].status == "timeout"
    assert result.selected_model == "intelliroute-balanced"
    assert result.fallback_used is True


def test_unknown_primary_model():
    with pytest.raises(ValueError):
        get_fallback_chain("unknown-model")


def test_fallback_attempt_limit():
    for model in PROVIDERS:
        chain = get_fallback_chain(model)

        assert len(chain) <= 3
        assert len(chain) == len(set(chain))
        assert chain[0] == model
