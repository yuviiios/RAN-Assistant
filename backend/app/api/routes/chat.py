"""Conversational QA endpoint — orchestrates retrieval + response agent."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.schemas import ChatRequest, ChatResponse
from backend.app.services.chat_service import ChatService, get_chat_service

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    return await service.answer(payload)
