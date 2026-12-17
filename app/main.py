"""FastAPI application entrypoint, security middleware, logging, and health endpoint."""

import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import api_v1_router
from app.core.config import settings
from app.core.database import check_database_connectivity, get_db

logger = logging.getLogger("bwp.api")

is_production = settings.ENVIRONMENT == "production"

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Centralized API for the Buddhist Welfare Program (BWP) — "
        "referral-based, KYC-reviewed donation platform."
    ),
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Request-ID"],
)


@app.middleware("http")
async def request_context_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Enforce production HTTPS and emit sanitized request logs without payloads."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    started_at = time.perf_counter()

    if is_production and request.url.scheme != "https":
        response = JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=_error_payload(
                code="HTTPS_REQUIRED",
                message="HTTPS is required.",
            ),
        )
        response.headers["X-Request-ID"] = request_id
        logger.warning(
            "request_id=%s method=%s path=%s status=%s insecure_transport=true",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
        )
        return response

    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started_at) * 1000.0
    response.headers["X-Request-ID"] = request_id
    if is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


def _error_payload(
    code: str,
    message: str,
    details: Any = None,
) -> dict[str, Any]:
    error_body: dict[str, Any] = {
        "code": code,
        "message": message,
    }
    if details is not None:
        error_body["details"] = details
    return {"error": error_body}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    _request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Return standardized JSON for HTTP exceptions."""
    message = exc.detail if isinstance(exc.detail, str) else "HTTP request error"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(
            code=f"HTTP_{exc.status_code}",
            message=message,
        ),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return standardized JSON for validation errors without echoing raw input values."""
    sanitized_errors = [
        {
            "loc": [str(part) for part in err.get("loc", ())],
            "msg": err.get("msg", "Invalid value"),
            "type": err.get("type", "value_error"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=_error_payload(
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details=sanitized_errors,
        ),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Log diagnostics server-side and return generic 500 JSON to clients."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception(
        "Unhandled error request_id=%s method=%s path=%s",
        request_id,
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
        ),
    )


app.include_router(api_v1_router)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/health", tags=["Health"], summary="Service and database health check")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify API readiness and PostgreSQL connectivity via SELECT 1."""
    if not check_database_connectivity(db):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connectivity check failed",
        )
    return {"status": "ok", "database": "connected"}
