"""Application settings, loaded from environment variables or a .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Vyapnexa AI"
    app_version: str = "0.1.0"
    environment: Literal["local", "test", "production"] = "local"

    database_url: str = "postgresql+psycopg://vyapnexa:vyapnexa@localhost:5432/vyapnexa"

    # Comma-separated list of allowed frontend origins.
    cors_origins: str = "http://localhost:5173"

    # Bronze layer: original uploaded files are kept here, untouched.
    bronze_dir: str = "storage/bronze"
    max_upload_mb: int = 5
    max_rows: int = 50_000

    # AI assistant. "fake" is a scripted demo model that needs no key; "gemini" is a real model.
    llm_provider: Literal["fake", "gemini"] = "fake"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"
    assistant_max_steps: int = 4
    assistant_requests_per_minute: int = 20

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
