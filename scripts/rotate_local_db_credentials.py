"""Rotate the local-only PostgreSQL role credentials without printing them."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from app.db.driver import configure_libpq_search_path


ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"


def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for line in ENV_FILE.read_text(encoding="ascii").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key] = value
    return values


def main() -> None:
    values = read_env()
    configure_libpq_search_path()
    import psycopg
    from psycopg import sql

    new_secrets = {
        "POSTGRES_ADMIN_PASSWORD": secrets.token_hex(32),
        "DATABASE_MIGRATION_PASSWORD": secrets.token_hex(32),
        "DATABASE_APP_PASSWORD": secrets.token_hex(32),
    }
    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="postgres",
        user="postgres",
        password=values["POSTGRES_ADMIN_PASSWORD"],
        autocommit=True,
    ) as connection:
        for role, secret_name in (
            ("postgres", "POSTGRES_ADMIN_PASSWORD"),
            ("invoiceguard_owner", "DATABASE_MIGRATION_PASSWORD"),
            ("invoiceguard_app", "DATABASE_APP_PASSWORD"),
        ):
            statement = sql.SQL("ALTER ROLE {} WITH PASSWORD {}").format(
                sql.Identifier(role), sql.Literal(new_secrets[secret_name])
            )
            connection.execute(statement)

    admin_password = new_secrets["POSTGRES_ADMIN_PASSWORD"]
    owner_password = new_secrets["DATABASE_MIGRATION_PASSWORD"]
    app_password = new_secrets["DATABASE_APP_PASSWORD"]
    values.update(
        {
            "POSTGRES_ADMIN_PASSWORD": admin_password,
            "DATABASE_URL": f"postgresql+psycopg://invoiceguard_app:{app_password}@127.0.0.1:55432/invoiceguard_dev",
            "DATABASE_MIGRATION_URL": f"postgresql+psycopg://invoiceguard_owner:{owner_password}@127.0.0.1:55432/invoiceguard_dev",
            "TEST_DATABASE_URL": f"postgresql+psycopg://invoiceguard_app:{app_password}@127.0.0.1:55432/invoiceguard_test",
            "TEST_MIGRATION_DATABASE_URL": f"postgresql+psycopg://invoiceguard_owner:{owner_password}@127.0.0.1:55432/invoiceguard_test",
        }
    )
    values.pop("DATABASE_MIGRATION_PASSWORD", None)
    values.pop("DATABASE_APP_PASSWORD", None)
    output = "\n".join(f"{key}={value}" for key, value in values.items()) + "\n"
    temp_file = ENV_FILE.with_suffix(".env.tmp")
    temp_file.write_text(output, encoding="ascii")
    os.replace(temp_file, ENV_FILE)
    print("Local PostgreSQL credentials rotated; secret values were not displayed.")


if __name__ == "__main__":
    main()
