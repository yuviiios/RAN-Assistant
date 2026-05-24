"""Liveness / readiness."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.app.core.config import get_settings
from backend.app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    s = get_settings()
    return HealthResponse(
        app=s.app_name,
        env=s.app_env,
        timestamp=datetime.now(timezone.utc),
    )
