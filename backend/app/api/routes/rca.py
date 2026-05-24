"""Root Cause Analysis endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas import RCARequest, RCAResponse
from backend.app.services.rca_service import RCAService, get_rca_service

router = APIRouter()


@router.post("", response_model=RCAResponse)
async def analyze(
    payload: RCARequest,
    service: RCAService = Depends(get_rca_service),
) -> RCAResponse:
    return await service.analyze(payload)
