"""Retrieval agent — wraps the retrieval service and emits a reasoning trace."""
from __future__ import annotations

from dataclasses import dataclass

from agents.base import BaseAgent
from backend.app.schemas import (
    ReasoningStep,
    RetrievalRequest,
    RetrievedChunk,
)


@dataclass
class RetrievalAgentResult:
    chunks: list[RetrievedChunk]
    reasoning: list[ReasoningStep]


class RetrievalAgent(BaseAgent):
    name = "retrieval"

    def __init__(self, retrieval_service) -> None:  # noqa: ANN001
        super().__init__()
        self._service = retrieval_service

    async def run(
        self, query: str, top_k: int | None = None
    ) -> RetrievalAgentResult:
        trace = self.trace()
        trace.add("plan", f"Hybrid retrieve top_k={top_k} for query")
        result = await self._service.retrieve(
            RetrievalRequest(query=query, top_k=top_k, use_rerank=True)
        )
        trace.add(
            "retrieve",
            f"got {len(result.chunks)} chunks, rerank={result.used_rerank}, "
            f"latency={result.latency_ms:.1f}ms",
        )
        return RetrievalAgentResult(chunks=result.chunks, reasoning=trace.steps)
