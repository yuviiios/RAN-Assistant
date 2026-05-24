"""HTTP middleware: request-id injection + access logging + timing."""
from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from backend.app.core.logging import get_logger, request_id_ctx

log = get_logger("http")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a request-id, time the request, log start/end."""

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        token = request_id_ctx.set(rid)
        start = time.perf_counter()
        log.info(f"--> {request.method} {request.url.path}")
        try:
            response = await call_next(request)
        except Exception:
            log.exception(f"!!  {request.method} {request.url.path}")
            raise
        finally:
            request_id_ctx.reset(token)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["x-request-id"] = rid
        response.headers["x-response-time-ms"] = f"{elapsed_ms:.1f}"
        log.info(
            f"<-- {request.method} {request.url.path} "
            f"{response.status_code} ({elapsed_ms:.1f}ms)"
        )
        return response
