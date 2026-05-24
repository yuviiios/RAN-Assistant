"""KPI anomaly interpretation endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas import KPIRequest, KPIResponse
from backend.app.services.kpi_service import KPIService, get_kpi_service

router = APIRouter()


@router.post("/analyze", response_model=KPIResponse)
async def analyze(
    payload: KPIRequest,
    service: KPIService = Depends(get_kpi_service),
) -> KPIResponse:
    return await service.analyze(payload)
