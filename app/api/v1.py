"""Version 1 invoice and system routes."""

from fastapi import APIRouter, Depends, Query, Request, status

from app.core.errors import DatabaseUnavailableError, NotFoundError
from app.repositories.invoices import InvoiceRepository
from app.schemas.invoice import InvoiceCreate, InvoiceList, InvoiceRead
from app.services.invoices import InvoiceService

router = APIRouter(prefix="/api/v1")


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
    tags=["invoices"],
)
def create_invoice(
    payload: InvoiceCreate,
    service: InvoiceService = Depends(get_invoice_service),
) -> InvoiceRead:
    return service.create(payload)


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
