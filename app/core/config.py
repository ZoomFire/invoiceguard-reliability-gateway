"""Environment-based application settings."""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InvoiceGuard"
    app_env: Literal["development", "test", "portfolio", "production"] = "development"
    log_level: str = "INFO"
    database_url: str | None = None
    database_migration_url: str | None = None
    test_database_url: str | None = None
    test_migration_database_url: str | None = None
    postgres_bin_dir: str | None = None
    provider_mode: Literal["disabled", "mock"] = "mock"
    mock_provider_base_url: str = "http://127.0.0.1:8010"
    worker_poll_interval_seconds: float = 0.25
    worker_lease_seconds: int = 30
    worker_max_attempts: int = 5
    retry_base_delay_seconds: float = 1.0
    retry_max_delay_seconds: float = 30.0
    retry_jitter_fraction: float = 0.2
    worker_heartbeat_stale_seconds: int = 15
    mock_webhook_secret: str | None = None
    webhook_max_clock_skew_seconds: int = 300
    webhook_max_payload_bytes: int = 65536
    max_request_body_bytes: int = 1_048_576
    api_rate_limit_per_minute: int = 120
    webhook_rate_limit_per_minute: int = 300
    mock_provider_allow_webhook_simulation: bool = False
    invoiceguard_webhook_url: str = "http://127.0.0.1:8000/api/v1/webhooks/mock-provider"
    mock_webhook_allowed_host: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def reject_unsupported_production_mode(self) -> "Settings":
        if self.app_env == "production":
            raise ValueError(
                "Production mode is unavailable until a production provider adapter "
                "and production-safe worker configuration are implemented."
            )
        if self.app_env == "portfolio" and self.provider_mode != "mock":
            raise ValueError("Portfolio mode requires the mock provider; real provider submission is unavailable.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
