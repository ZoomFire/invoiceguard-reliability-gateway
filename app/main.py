"""FastAPI application composition root."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import router as v1_router
from app.core.config import get_settings
from app.core.errors import ConflictError, DatabaseUnavailableError, NotFoundError
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware, RequestSizeLimitMiddleware
from app.db.session import create_database_engine, create_session_factory
from app.repositories.invoices import (
    DuplicateInvoiceError,
    InvoiceRepository,
    SqlAlchemyInvoiceRepository,
)
from app.providers.contracts import EInvoiceProvider, ProviderUnavailable
from app.providers.mock_marmin import MockMarminProvider, create_http_client
from app.providers.submissions import (
    ProviderSubmissionRepository,
    SqlAlchemyProviderSubmissionRepository,
    SubmissionOutcomeUncertain,
)
from app.repositories.jobs import SqlAlchemyJobRepository
from app.repositories.webhooks import SqlAlchemyWebhookRepository

logger = logging.getLogger("invoiceguard")


def create_app(
    repository: InvoiceRepository | None = None,
    *,
    provider: EInvoiceProvider | None = None,
    submission_repository: ProviderSubmissionRepository | None = None,
    job_repository: SqlAlchemyJobRepository | None = None,
) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = None
    if repository is None and settings.database_url:
        engine = create_database_engine(settings.database_url)
        repository = SqlAlchemyInvoiceRepository(engine, create_session_factory(engine))
    session_factory = create_session_factory(engine) if engine is not None else getattr(repository, "_session_factory", None)
    active_engine = engine or getattr(repository, "_engine", None)
    http_client = None
    if provider is None and settings.provider_mode == "mock":
        http_client = create_http_client(settings.mock_provider_base_url)
        provider = MockMarminProvider(http_client)
    if submission_repository is None and active_engine is not None and session_factory is not None:
        submission_repository = SqlAlchemyProviderSubmissionRepository(active_engine, session_factory)
    if job_repository is None and active_engine is not None and session_factory is not None:
        job_repository = SqlAlchemyJobRepository(active_engine, session_factory)
    webhook_repository = (
        SqlAlchemyWebhookRepository(active_engine, session_factory)
        if active_engine is not None and session_factory is not None else None
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info("application started", extra={"environment": settings.app_env})
        yield
        if engine is not None:
            engine.dispose()
        if http_client is not None:
            http_client.close()
        logger.info("application stopped")

    app = FastAPI(
        title=settings.app_name + " API",
        description=(
            "InvoiceGuard machine API. Tenant identity and scopes are derived from an authenticated API key."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.invoice_repository = repository
    app.state.database_engine = engine
    app.state.session_factory = session_factory
    app.state.webhook_repository = webhook_repository
    app.state.provider = provider
    app.state.provider_submission_repository = submission_repository
    app.state.job_repository = job_repository
    app.state.settings = settings
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=settings.max_request_body_bytes)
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

    @app.exception_handler(ProviderUnavailable)
    async def provider_unavailable(request: Request, exc: ProviderUnavailable) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_body(request, "provider_unavailable", str(exc)),
        )

    @app.exception_handler(SubmissionOutcomeUncertain)
    async def provider_uncertain(request: Request, exc: SubmissionOutcomeUncertain) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content={
                **error_body(request, "provider_outcome_uncertain", "Provider may have accepted this invoice; query status before any further action."),
                "submission": jsonable_encoder(exc.record),
            },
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

    web_dist = Path(__file__).resolve().parent.parent / "web" / "dist"
    if (web_dist / "index.html").is_file():
        def serve_frontend(
            request: Request, frontend_path: str = ""
        ) -> FileResponse | JSONResponse:
            if frontend_path == "api" or frontend_path.startswith("api/"):
                return JSONResponse(
                    status_code=404,
                    content=error_body(request, "not_found", "Not found."),
                )
            root = web_dist.resolve()
            candidate = (root / frontend_path).resolve()
            if candidate.is_relative_to(root) and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(root / "index.html")

        app.add_api_route("/", serve_frontend, methods=["GET"], include_in_schema=False)
        app.add_api_route(
            "/{frontend_path:path}",
            serve_frontend,
            methods=["GET"],
            include_in_schema=False,
        )

    return app


app = create_app()
