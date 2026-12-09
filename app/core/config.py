"""Environment-based application settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InvoiceGuard"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str | None = None
    database_migration_url: str | None = None
    test_database_url: str | None = None
    test_migration_database_url: str | None = None
    postgres_bin_dir: str | None = None
    provider_mode: Literal["disabled", "mock"] = "disabled"
    mock_provider_base_url: str = "http://127.0.0.1:8010"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
