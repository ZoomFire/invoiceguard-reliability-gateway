"""Version 1 invoice and system routes."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status

from app.core.errors import DatabaseUnavailableError, NotFoundError
from app.repositories.invoices import InvoiceRepository
from app.schemas.invoice import InvoiceCreate, InvoiceList, InvoiceRead
from app.services.invoices import InvoiceService

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("invoiceguard.api")


def get_invoice_service(request: Request) -> InvoiceService:
    """Provide the app-scoped repository to a route service."""
    repository: InvoiceRepository = request.app.state.invoice_repository
    if repository is None:
        raise DatabaseUnavailableError()
    return InvoiceService(repository)


@router.get("", tags=["system"])
def api_info() -> dict[str, str]:
    return {"name": "InvoiceGuard API", "version": "v1"}


@router.post(
    "/invoices",
    response_model=InvoiceRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {
            "description": "Invoice created or the original successful response replayed.",
            "headers": {
                "Idempotency-Replayed": {
                    "description": "true when this response replays a prior committed result; false for the first create.",
                    "schema": {"type": "string", "enum": ["true", "false"]},
                }
            },
        },
        409: {"description": "Idempotency key reused with different data or invoice reference already exists."},
    },
    tags=["invoices"],
)
def create_invoice(
    payload: InvoiceCreate,
    response: Response,
    request: Request,
    idempotency_key: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
            pattern=r"^[A-Za-z0-9._:-]+$",
            description="Required opaque key (1–128 ASCII letters, digits, dot, underscore, colon, or hyphen).",
        ),
    ],
    service: InvoiceService = Depends(get_invoice_service),
) -> InvoiceRead:
    invoice, replayed = service.create_idempotent(payload, idempotency_key)
    response.headers["Idempotency-Replayed"] = "true" if replayed else "false"
    logger.info(
        "invoice creation completed",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "operation": "invoice.create.v1",
            "idempotency_replayed": replayed,
        },
    )
    return invoice


@router.get("/invoices", response_model=InvoiceList, tags=["invoices"])
def list_invoices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: InvoiceService = Depends(get_invoice_service),
) -> InvoiceList:
    return service.list(page=page, page_size=page_size)


@router.get("/invoices/{invoice_id}", response_model=InvoiceRead, tags=["invoices"])
def get_invoice(
    invoice_id: str,
    service: InvoiceService = Depends(get_invoice_service),
) -> InvoiceRead:
    invoice = service.get(invoice_id)
    if invoice is None:
        raise NotFoundError("Invoice was not found.")
    return invoice
