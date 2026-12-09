"""FastAPI application composition root."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import router as v1_router
from app.core.config import get_settings
from app.core.errors import ConflictError, DatabaseUnavailableError, NotFoundError
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import create_database_engine, create_session_factory
from app.repositories.invoices import (
    DuplicateInvoiceError,
    InvoiceRepository,
    SqlAlchemyInvoiceRepository,
)

logger = logging.getLogger("invoiceguard")


def create_app(repository: InvoiceRepository | None = None) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = None
    if repository is None and settings.database_url:
        engine = create_database_engine(settings.database_url)
        repository = SqlAlchemyInvoiceRepository(engine, create_session_factory(engine))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info("application started", extra={"environment": settings.app_env})
        yield
        if engine is not None:
            engine.dispose()
        logger.info("application stopped")

    app = FastAPI(
        title=settings.app_name + " API",
        description=(
            "Independent portfolio API. Invoice creation requires a scoped Idempotency-Key; "
            "the demo tenant is fixed until authentication is implemented."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.invoice_repository = repository
    app.state.database_engine = engine
    app.add_middleware(RequestContextMiddleware)
    app.include_router(v1_router)

    def error_body(request: Request, code: str, message: str, details: object = None) -> dict:
        return {
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": getattr(request.state, "request_id", None),
            }
        }

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", tags=["system"])
    def ready(request: Request) -> JSONResponse:
        active_repository: InvoiceRepository | None = request.app.state.invoice_repository
        if active_repository is None or not active_repository.check_ready():
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ready", "storage": "postgresql"})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"location": list(error["loc"]), "message": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=error_body(request, "validation_error", "Request validation failed.", details),
        )

    @app.exception_handler(NotFoundError)
    async def not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=error_body(request, "not_found", exc.message),
        )

    @app.exception_handler(DuplicateInvoiceError)
    @app.exception_handler(ConflictError)
    async def conflict(request: Request, exc: Exception) -> JSONResponse:
        message = exc.message if isinstance(exc, ConflictError) else str(exc)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=error_body(request, "conflict", message),
        )

    @app.exception_handler(DatabaseUnavailableError)
    async def database_unavailable(request: Request, exc: DatabaseUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_body(request, "database_unavailable", exc.message),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            content=error_body(request, "http_error", str(exc.detail)),
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled application error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_body(request, "internal_error", "An unexpected error occurred."),
        )

    return app


app = create_app()
