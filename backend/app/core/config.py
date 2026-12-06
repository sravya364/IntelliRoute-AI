from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "IntelliRoute AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    provider_mode: str = "mock"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_timeout: float = 120.0
    ollama_lite_model: str = "qwen2.5:0.5b"
    ollama_balanced_model: str = "qwen2.5:1.5b"
    ollama_pro_model: str = "qwen2.5:3b"
    ollama_enabled_models: str = "intelliroute-lite,intelliroute-balanced,intelliroute-pro"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
