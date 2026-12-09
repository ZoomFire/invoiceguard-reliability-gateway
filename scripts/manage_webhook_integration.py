"""Map a provider account to a tenant for local synthetic webhook delivery."""

import argparse
from uuid import UUID

from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID, TenantModel, WebhookIntegrationModel
from app.db.session import create_database_engine, create_session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage local provider-account tenant mappings.")
    parser.add_argument("provider_account_id")
    parser.add_argument("--tenant-id", type=UUID, default=DEFAULT_TENANT_ID)
    args = parser.parse_args()
    settings = get_settings()
    if settings.app_env not in {"development", "test"}:
        raise SystemExit("This utility is restricted to local development/test environments.")
    url = settings.database_migration_url or settings.database_url
    if not url:
        raise SystemExit("DATABASE_MIGRATION_URL or DATABASE_URL is required.")
    engine = create_database_engine(url)
    try:
        factory = create_session_factory(engine)
        with factory.begin() as session:
            if session.get(TenantModel, args.tenant_id) is None:
                raise SystemExit("Tenant does not exist.")
            exists = session.scalar(select(WebhookIntegrationModel.id).where(
                WebhookIntegrationModel.provider == "mock_marmin",
                WebhookIntegrationModel.provider_account_id == args.provider_account_id,
            ))
            if exists is not None:
                raise SystemExit("Provider account mapping already exists.")
            session.add(WebhookIntegrationModel(
                tenant_id=args.tenant_id, provider="mock_marmin", provider_account_id=args.provider_account_id,
            ))
        print(f"Mapped mock provider account to tenant {args.tenant_id}.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
