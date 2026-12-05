import httpx
import pytest

from unittest.mock import AsyncMock, patch

from backend.app.providers.ollama import OllamaProvider


def create_provider():
    return OllamaProvider(
        model="intelliroute-lite",
        ollama_model="qwen2.5:0.5b",
    )


def mock_response(data, status=200):
    return httpx.Response(
        status,
        json=data,
        request=httpx.Request(
            "POST",
            "http://127.0.0.1:11434/api/generate",
        ),
    )


@pytest.mark.asyncio
async def test_successful_ollama_response():
    provider = create_provider()

    response = mock_response({
        "response": "Docker is a container platform.",
        "done": True,
        "prompt_eval_count": 8,
        "eval_count": 7,
    })

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
        post.return_value = response

        result = await provider.generate("Explain Docker")

        assert result.simulated is False
        assert result.input_tokens == 8
        assert result.output_tokens == 7
        assert result.cost_usd == 0.0
        assert result.content == "Docker is a container platform."
        assert result.latency_ms >= 0

        assert post.call_args.kwargs["json"]["stream"] is False
        assert post.call_args.kwargs["json"]["model"] == "qwen2.5:0.5b"


@pytest.mark.asyncio
async def test_empty_ollama_response():
    provider = create_provider()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
        post.return_value = mock_response({
            "response": "",
            "done": True,
        })

        with pytest.raises(ValueError):
            await provider.generate("Hello")


@pytest.mark.asyncio
async def test_incomplete_ollama_response():
    provider = create_provider()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
        post.return_value = mock_response({
            "response": "Partial response",
            "done": False,
        })

        with pytest.raises(ValueError):
            await provider.generate("Hello")


@pytest.mark.asyncio
async def test_ollama_server_error():
    provider = create_provider()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
        post.return_value = mock_response({
            "error": "Model unavailable",
        }, status=404)

        with pytest.raises(httpx.HTTPStatusError):
            await provider.generate("Hello")


@pytest.mark.asyncio
async def test_ollama_timeout():
    provider = create_provider()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
        post.side_effect = httpx.ReadTimeout("Inference timeout")

        with pytest.raises(httpx.ReadTimeout):
            await provider.generate("Hello")
