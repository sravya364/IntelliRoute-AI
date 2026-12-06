from backend.app.core.config import settings
from backend.app.providers.mock import PROVIDERS
from backend.app.providers.ollama import OllamaProvider


def get_providers(mode=None):

    mode = mode or settings.provider_mode

    if mode == "mock":
        return PROVIDERS

    if mode == "ollama":

        model_mapping = {
            "intelliroute-lite": settings.ollama_lite_model,
            "intelliroute-balanced": settings.ollama_balanced_model,
            "intelliroute-pro": settings.ollama_pro_model,
        }

        enabled = {
            name.strip()
            for name in settings.ollama_enabled_models.split(",")
            if name.strip()
        }

        if not enabled or not enabled.issubset(model_mapping):
            raise ValueError("Invalid enabled Ollama models")

        return {
            name: OllamaProvider(
                model=name,
                ollama_model=ollama_model,
                base_url=settings.ollama_base_url,
                timeout=settings.ollama_timeout,
            )
            for name, ollama_model in model_mapping.items()
            if name in enabled
        }

    raise ValueError(f"Unsupported provider mode: {mode}")
