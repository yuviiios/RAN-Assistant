"""Structured logging via loguru with request-id correlation."""
from __future__ import annotations

import logging
import sys
from contextvars import ContextVar

from loguru import logger

from backend.app.core.config import get_settings

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


class _InterceptHandler(logging.Handler):
    """Route stdlib logging (uvicorn, fastapi) through loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def _patch_record(record: dict) -> None:
    record["extra"].setdefault("request_id", request_id_ctx.get() or "-")


def configure_logging() -> None:
    settings = get_settings()
    logger.remove()
    logger.configure(patcher=_patch_record)
    fmt = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
        "| <level>{level: <8}</level> "
        "| <cyan>{extra[request_id]}</cyan> "
        "| <magenta>{name}:{function}:{line}</magenta> "
        "- <level>{message}</level>"
    )
    logger.add(sys.stdout, level=settings.log_level, format=fmt, enqueue=False)

    logging.basicConfig(handlers=[_InterceptHandler()], level=0, force=True)
    for noisy in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi"):
        logging.getLogger(noisy).handlers = [_InterceptHandler()]
        logging.getLogger(noisy).propagate = False


def get_logger(name: str | None = None):
    return logger.bind(component=name) if name else logger
