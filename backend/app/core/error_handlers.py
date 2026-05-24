"""Global exception handlers — convert exceptions to structured JSON."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse

from backend.app.core.exceptions import AppError
from backend.app.core.logging import get_logger

log = get_logger("errors")


def _payload(code: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):  # noqa: ANN001
        log.warning(f"AppError [{exc.code}]: {exc.message}")
        return ORJSONResponse(
            status_code=exc.status_code,
            content=_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):  # noqa: ANN001
        return ORJSONResponse(
            status_code=422,
            content=_payload("validation_error", "Invalid request", {"errors": exc.errors()}),
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):  # noqa: ANN001
        log.exception(f"Unhandled error: {exc}")
        return ORJSONResponse(
            status_code=500,
            content=_payload("internal_error", "Unexpected server error"),
        )
