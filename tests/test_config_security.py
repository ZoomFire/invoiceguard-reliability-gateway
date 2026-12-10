"""Fail-closed checks for unsupported production configuration."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("provider_mode", ["mock", "disabled"])
def test_production_mode_fails_until_a_production_provider_exists(provider_mode: str) -> None:
    with pytest.raises(ValidationError, match="Production mode is unavailable"):
        Settings.model_validate({
            "app_env": "production",
            "database_url": "postgresql+psycopg://app:secret@db.example/invoiceguard",
            "provider_mode": provider_mode,
        })


def test_local_development_keeps_the_mock_provider_available() -> None:
    settings = Settings.model_validate({"app_env": "development", "provider_mode": "mock"})
    assert settings.app_env == "development"
    assert settings.provider_mode == "mock"


def test_portfolio_mode_is_explicit_and_keeps_mock_provider_only() -> None:
    settings = Settings.model_validate({"app_env": "portfolio", "provider_mode": "mock"})
    assert settings.app_env == "portfolio"
    assert settings.provider_mode == "mock"


def test_portfolio_mode_rejects_disabled_provider_configuration() -> None:
    with pytest.raises(ValidationError, match="Portfolio mode requires the mock provider"):
        Settings.model_validate({"app_env": "portfolio", "provider_mode": "disabled"})


def test_unknown_environment_name_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate({"app_env": "prodution"})
