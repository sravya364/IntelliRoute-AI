import pytest

from backend.app.providers.mock import PROVIDERS


def test_available_models():
    assert set(PROVIDERS) == {
        "intelliroute-lite",
        "intelliroute-balanced",
        "intelliroute-pro",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("model", list(PROVIDERS))
async def test_provider_response(model):
    response = await PROVIDERS[model].generate(
        "Explain artificial intelligence"
    )

    assert response.model == model
    assert response.content
    assert response.input_tokens > 0
    assert response.output_tokens > 0
    assert response.cost_usd > 0
    assert response.latency_ms > 0
    assert response.simulated is True


@pytest.mark.asyncio
async def test_model_cost_order():
    prompt = "Explain artificial intelligence"

    lite = await PROVIDERS["intelliroute-lite"].generate(prompt)
    balanced = await PROVIDERS["intelliroute-balanced"].generate(prompt)
    pro = await PROVIDERS["intelliroute-pro"].generate(prompt)

    assert lite.cost_usd < balanced.cost_usd < pro.cost_usd
