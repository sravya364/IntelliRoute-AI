import pytest

from backend.app.providers.factory import get_providers
from backend.app.providers.mock import MockProvider
from backend.app.providers.ollama import OllamaProvider


def test_mock_provider_factory():
    providers = get_providers("mock")

    assert len(providers) == 3

    assert all(
        isinstance(provider, MockProvider)
        for provider in providers.values()
    )


def test_ollama_provider_factory():
    providers = get_providers("ollama")

    assert len(providers) == 3

    assert all(
        isinstance(provider, OllamaProvider)
        for provider in providers.values()
    )


def test_ollama_model_mapping():
    providers = get_providers("ollama")

    assert providers["intelliroute-lite"].ollama_model == "qwen2.5:0.5b"
    assert providers["intelliroute-balanced"].ollama_model == "qwen2.5:1.5b"
    assert providers["intelliroute-pro"].ollama_model == "qwen2.5:3b"


def test_invalid_provider_mode():
    with pytest.raises(ValueError):
        get_providers("invalid")
