"""HTTPX adapter for the local mock of Marmin's provider role."""

import httpx
from urllib.parse import quote
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from app.providers.contracts import (
    InvoiceSubmission,
    ProviderError,
    ProviderProtocolError,
    ProviderResult,
    ProviderTimeout,
    ProviderUnavailable,
    provider_result_from_json,
)


class MockMarminProvider:
    name = "mock_marmin"
    # This simulator commits and serves reads from one SQLite database. Its 404 is definitive.
    not_found_is_definitive = True

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def submit_invoice(
        self, invoice: InvoiceSubmission, *, correlation_id: str, scenario: str | None = None
    ) -> ProviderResult:
        headers = {"X-Correlation-ID": correlation_id}
        if scenario:
            headers["X-Mock-Scenario"] = scenario
        try:
            response = self._client.post(
                "/v1/invoices",
                headers=headers,
                json={
                    "external_reference": invoice.external_reference,
                    "invoice_id": invoice.invoice_id,
                    "reference_number": invoice.reference_number,
                    "currency": invoice.currency,
                    "total_amount": invoice.total_amount,
                },
            )
        except httpx.TimeoutException as exc:
            raise ProviderTimeout(
                "Provider request timed out; acceptance may have occurred.", accepted_may_have_occurred=True
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("Provider is unavailable.") from exc
        if response.status_code == 429:
            delay = parse_retry_after(response.headers.get("Retry-After"))
            raise ProviderError(
                "Provider rate limit was reached.", status_code=429,
                retry_after_seconds=delay, safe_to_retry=True, accepted_may_have_occurred=False,
            )
        if response.status_code == 503:
            # The mock's 503 scenario is injected before it writes a provider record.
            raise ProviderUnavailable(
                "Provider is temporarily unavailable.", status_code=503,
                safe_to_retry=True, accepted_may_have_occurred=False,
            )
        if response.status_code == 422:
            raise ProviderError("Provider rejected invoice validation.", status_code=422)
        if response.status_code >= 400:
            raise ProviderError("Provider returned an error.", status_code=response.status_code)
        try:
            return provider_result_from_json(response.json())
        except (ValueError, ProviderProtocolError) as exc:
            raise ProviderProtocolError("Provider returned a malformed response.") from exc

    def get_status(self, external_reference: str, *, correlation_id: str) -> ProviderResult:
        try:
            response = self._client.get(
                f"/v1/invoices/by-reference/{quote(external_reference, safe='')}",
                headers={"X-Correlation-ID": correlation_id},
            )
        except httpx.TimeoutException as exc:
            raise ProviderTimeout("Provider status lookup timed out.", accepted_may_have_occurred=True) from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("Provider is unavailable.") from exc
        if response.status_code == 404:
            return ProviderResult(self.name, external_reference, None, "not_found", "Mock has no record.")
        if response.status_code >= 400:
            raise ProviderUnavailable("Provider status lookup failed.", status_code=response.status_code)
        try:
            return provider_result_from_json(response.json())
        except (ValueError, ProviderProtocolError) as exc:
            raise ProviderProtocolError("Provider returned a malformed response.") from exc


def create_http_client(base_url: str, *, timeout_seconds: float = 1.0) -> httpx.Client:
    """Create a pooled client for loopback-only mock service URLs."""
    parsed = httpx.URL(base_url)
    if (
        parsed.scheme != "http"
        or parsed.host not in {"127.0.0.1", "::1"}
        or bool(parsed.username)
        or bool(parsed.password)
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("The mock provider URL must use HTTP on loopback only.")
    return httpx.Client(
        base_url=base_url.rstrip("/"),
        timeout=httpx.Timeout(timeout_seconds, connect=0.25, pool=0.25),
        follow_redirects=False,
        trust_env=False,
        headers={"Accept": "application/json", "User-Agent": "InvoiceGuard-local-demo/1.0"},
    )


def parse_retry_after(value: str | None, *, now: datetime | None = None) -> int | None:
    """Parse Retry-After delta-seconds or HTTP-date into a nonnegative delay."""
    if value is None:
        return None
    stripped = value.strip()
    if stripped.isdigit():
        return int(stripped)
    try:
        target = parsedate_to_datetime(stripped)
    except (TypeError, ValueError, OverflowError):
        return None
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return max(0, int((target - current).total_seconds() + 0.999))
