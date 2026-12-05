from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "IntelliRoute AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    provider_mode: str = "mock"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
