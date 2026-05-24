"""Raw retrieval endpoint — exposes hybrid retrieval + reranker for debugging/UI traces."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas import RetrievalRequest, RetrievalResponse
from backend.app.services.retrieval_service import (
    RetrievalService,
    get_retrieval_service,
)

router = APIRouter()


@router.post("", response_model=RetrievalResponse)
async def retrieve(
    payload: RetrievalRequest,
    service: RetrievalService = Depends(get_retrieval_service),
) -> RetrievalResponse:
    return await service.retrieve(payload)
