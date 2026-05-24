"""Chat service — multi-agent orchestration entry point.

Skeleton: delegates to RetrievalAgent + ResponseAgent. Real LLM call is wired in step 3.
"""
from __future__ import annotations

import time
from functools import lru_cache

from backend.app.core.logging import get_logger
from backend.app.schemas import ChatRequest, ChatResponse
from agents.response_agent import ResponseAgent
from agents.retrieval_agent import RetrievalAgent

log = get_logger("chat")


class ChatService:
    def __init__(
        self,
        retrieval_agent: RetrievalAgent,
        response_agent: ResponseAgent,
    ) -> None:
        self._retrieval = retrieval_agent
        self._response = response_agent

    async def answer(self, req: ChatRequest) -> ChatResponse:
        t0 = time.perf_counter()

        retrieval_result = await self._retrieval.run(
            query=req.query, top_k=req.top_k
        )
        response = await self._response.run(
            query=req.query,
            retrieved=retrieval_result.chunks,
            include_trace=req.include_trace,
        )

        latency = (time.perf_counter() - t0) * 1000
        log.info(f"chat answered citations={len(response.citations)} latency={latency:.1f}ms")

        return ChatResponse(
            answer=response.answer,
            citations=response.citations,
            reasoning=retrieval_result.reasoning + response.reasoning,
            confidence=response.confidence,
            latency_ms=latency,
            session_id=req.session_id,
        )


@lru_cache
def get_chat_service() -> ChatService:
    from backend.app.services.retrieval_service import get_retrieval_service

    return ChatService(
        retrieval_agent=RetrievalAgent(get_retrieval_service()),
        response_agent=ResponseAgent(),
    )
