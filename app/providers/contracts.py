"""Provider-neutral e-invoice submission contract."""

from dataclasses import dataclass
from typing import Literal, Protocol

ProviderStatus = Literal["pending", "accepted", "rejected", "validation_failed", "uncertain", "not_found"]


@dataclass(frozen=True)
class InvoiceSubmission:
    external_reference: str
    invoice_id: str
    reference_number: str
    currency: str
    total_amount: str


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    external_reference: str
    provider_invoice_id: str | None
    status: ProviderStatus
    message: str | None = None
    retry_after_seconds: int | None = None


class ProviderError(Exception):
    """A safe, normalized provider error without response-body leakage."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after_seconds: int | None = None,
        safe_to_retry: bool = False,
        accepted_may_have_occurred: bool = True,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds
        self.safe_to_retry = safe_to_retry
        self.accepted_may_have_occurred = accepted_may_have_occurred


class ProviderUnavailable(ProviderError):
    pass


class ProviderTimeout(ProviderError):
    def __init__(self, message: str, *, accepted_may_have_occurred: bool) -> None:
        super().__init__(message)
        self.accepted_may_have_occurred = accepted_may_have_occurred


class ProviderProtocolError(ProviderError):
    pass


class EInvoiceProvider(Protocol):
    name: str
    not_found_is_definitive: bool

    def submit_invoice(
        self, invoice: InvoiceSubmission, *, correlation_id: str, scenario: str | None = None
    ) -> ProviderResult: ...

    def get_status(self, external_reference: str, *, correlation_id: str) -> ProviderResult: ...


def provider_result_from_json(payload: object) -> ProviderResult:
    if not isinstance(payload, dict):
        raise ProviderProtocolError("Provider returned a malformed response.")
    try:
        status = payload["status"]
        if status not in {"pending", "accepted", "rejected", "validation_failed", "uncertain", "not_found"}:
            raise ValueError
        provider = payload["provider"]
        external_reference = payload["external_reference"]
        provider_invoice_id = payload.get("provider_invoice_id")
        message = payload.get("message")
        if not isinstance(provider, str) or not isinstance(external_reference, str):
            raise ValueError
        if provider_invoice_id is not None and not isinstance(provider_invoice_id, str):
            raise ValueError
        if message is not None and not isinstance(message, str):
            raise ValueError
        return ProviderResult(
            provider=provider,
            external_reference=external_reference,
            provider_invoice_id=provider_invoice_id,
            status=status,
            message=message,
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise ProviderProtocolError("Provider returned a malformed response.") from exc
