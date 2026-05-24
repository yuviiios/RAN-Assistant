"""Document ingestion endpoint — kicks off the ingest pipeline."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas import IngestRequest, IngestResponse
from backend.app.services.ingest_service import IngestService, get_ingest_service

router = APIRouter()


@router.post("", response_model=IngestResponse)
async def ingest(
    payload: IngestRequest,
    service: IngestService = Depends(get_ingest_service),
) -> IngestResponse:
    return await service.ingest(payload)
