"""API-key authentication and scope authorization for machine clients."""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.db.models import ApiKeyModel, TenantModel
from app.core.rate_limit import consume

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
logger = logging.getLogger("invoiceguard.security")
VALID_SCOPES = frozenset({"invoices:read", "invoices:write", "jobs:read", "audit:read", "ops:read", "admin:ops", "admin:recovery", "*"})


@dataclass(frozen=True)
class Principal:
    key_id: str
    tenant_id: UUID
    scopes: frozenset[str]


def issue_api_key(session_factory, tenant_id: UUID, scopes: list[str], expires_at: datetime | None = None) -> tuple[str, ApiKeyModel]:
    """Create a one-time credential; only its SHA-256 digest is stored."""
    key_id = secrets.token_hex(8)
    secret = secrets.token_urlsafe(32)
    plaintext = f"ig_{key_id}_{secret}"
    prefix = f"ig_{key_id}"
    row = ApiKeyModel(
        id=uuid4(), tenant_id=tenant_id, key_prefix=prefix,
        key_digest=hashlib.sha256(plaintext.encode("ascii")).hexdigest(),
        scopes=sorted(set(scopes)), status="active", expires_at=expires_at,
    )
    unknown_scopes = set(scopes) - VALID_SCOPES
    if unknown_scopes:
        raise ValueError("Unsupported API key scope.")
    with session_factory.begin() as session:
        if session.get(TenantModel, tenant_id) is None:
            raise ValueError("Tenant does not exist.")
        session.add(row)
        session.flush()
    return plaintext, row


def revoke_api_key(session_factory, key_id: str) -> bool:
    with session_factory.begin() as session:
        row = session.get(ApiKeyModel, UUID(key_id))
        if row is None or row.status == "revoked":
            return False
        row.status = "revoked"
        row.revoked_at = datetime.now(timezone.utc)
        return True


async def require_api_key(request: Request, credential: str | None = Security(api_key_header)) -> Principal:
    if not credential or len(credential) > 160:
        logger.warning("API authentication rejected", extra={"request_id": getattr(request.state, "request_id", None), "reason": "missing_or_oversized"})
        raise HTTPException(401, "Valid API credentials are required.", headers={"WWW-Authenticate": "ApiKey"})
    try:
        credential_bytes = credential.encode("ascii")
    except UnicodeEncodeError:
        logger.warning("API authentication rejected", extra={"request_id": getattr(request.state, "request_id", None), "reason": "non_ascii"})
        raise HTTPException(401, "Valid API credentials are required.", headers={"WWW-Authenticate": "ApiKey"}) from None
    parts = credential.split("_", 2)
    if len(parts) != 3 or parts[0] != "ig" or len(parts[1]) != 16:
        logger.warning("API authentication rejected", extra={"request_id": getattr(request.state, "request_id", None), "reason": "malformed"})
        raise HTTPException(401, "Valid API credentials are required.", headers={"WWW-Authenticate": "ApiKey"})
    factory = request.app.state.session_factory
    if factory is None:
        raise HTTPException(503, "Authentication service is unavailable.")
    principal: Principal | None = None
    try:
        with factory() as session:
            row = session.scalar(select(ApiKeyModel).where(ApiKeyModel.key_prefix == f"ig_{parts[1]}"))
            if row is None:
                valid = False
            else:
                presented = hashlib.sha256(credential_bytes).hexdigest()
                valid = hmac.compare_digest(row.key_digest, presented)
                valid = valid and row.status == "active"
                valid = valid and (row.expires_at is None or row.expires_at > datetime.now(timezone.utc))
                tenant = session.get(TenantModel, row.tenant_id) if valid else None
                valid = valid and tenant is not None and tenant.status == "active"
                if valid:
                    principal = Principal(str(row.id), row.tenant_id, frozenset(row.scopes))
    except OperationalError as exc:
        raise HTTPException(503, "Authentication service is unavailable.") from exc
    if not valid:
        logger.warning("API authentication rejected", extra={"request_id": getattr(request.state, "request_id", None), "reason": "invalid_expired_revoked_or_suspended"})
        raise HTTPException(401, "Valid API credentials are required.", headers={"WWW-Authenticate": "ApiKey"})
    assert principal is not None
    wait = consume(f"api-key:{principal.key_id}", per_minute=request.app.state.settings.api_rate_limit_per_minute)
    if wait is not None:
        raise HTTPException(429, "API request quota exceeded.", headers={"Retry-After": str(wait)})
    request.state.principal = principal
    return principal


def require_scope(scope: str):
    async def dependency(request: Request, principal: Principal = Depends(require_api_key)) -> Principal:
        if scope not in principal.scopes and "*" not in principal.scopes:
            logger.warning("API authorization denied", extra={"request_id": getattr(request.state, "request_id", None), "tenant_id": str(principal.tenant_id), "scope": scope})
            raise HTTPException(403, "This API key does not have the required permission.")
        return principal
    return dependency
