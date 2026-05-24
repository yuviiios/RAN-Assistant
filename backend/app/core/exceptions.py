"""Domain-level exceptions surfaced as HTTP errors via the global handler."""
from __future__ import annotations


class AppError(Exception):
    """Base for application errors. Maps to a JSON error response."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"


class RetrievalError(AppError):
    status_code = 503
    code = "retrieval_unavailable"


class IngestionError(AppError):
    status_code = 500
    code = "ingestion_failed"


class LLMError(AppError):
    status_code = 502
    code = "llm_upstream_error"
