"""Issue or revoke local API keys using the owner database credential."""

import argparse
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.core.auth import issue_api_key, revoke_api_key
from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID
from app.db.session import create_database_engine, create_session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage InvoiceGuard machine keys; plaintext is shown once on create.")
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("create")
    create.add_argument("--tenant-id", type=UUID, default=DEFAULT_TENANT_ID)
    create.add_argument("--scopes", default="invoices:read,invoices:write,jobs:read,audit:read")
    create.add_argument("--expires-days", type=int, default=90)
    revoke = commands.add_parser("revoke")
    revoke.add_argument("key_id", type=UUID)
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
        if args.action == "create":
            if args.expires_days <= 0 or args.expires_days > 365:
                raise SystemExit("--expires-days must be between 1 and 365.")
            scopes = [item.strip() for item in args.scopes.split(",") if item.strip()]
            if not scopes:
                raise SystemExit("At least one scope is required.")
            key, row = issue_api_key(factory, args.tenant_id, scopes, datetime.now(timezone.utc) + timedelta(days=args.expires_days))
            print(f"key_id={row.id}")
            print(f"credential={key}")
            print("Save this credential securely; it cannot be retrieved again.")
        else:
            print("revoked" if revoke_api_key(factory, str(args.key_id)) else "key not found or already revoked")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
