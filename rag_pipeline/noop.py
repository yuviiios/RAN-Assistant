"""Step-1 NoOp implementations so the API boots before the RAG stack lands.

Each method logs a warning so it's obvious the real pipeline isn't wired yet.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.core.logging import get_logger
from backend.app.schemas import RetrievedChunk
from rag_pipeline.interfaces import (
    HybridRetriever,
    IngestionPipeline,
    IngestionResult,
    Reranker,
)

log = get_logger("rag.noop")


class NoOpHybridRetriever(HybridRetriever):
    async def retrieve(
        self, query: str, top_k: int, filters: dict[str, Any] | None = None
    ) -> list[RetrievedChunk]:
        log.warning("NoOpHybridRetriever called — real retriever not wired yet")
        return []


class NoOpReranker(Reranker):
    async def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_k: int
    ) -> list[RetrievedChunk]:
        log.debug("NoOpReranker pass-through")
        return chunks[:top_k]


class NoOpIngestionPipeline(IngestionPipeline):
    async def run(self, source_dir: Path, rebuild_index: bool) -> IngestionResult:
        log.warning(
            f"NoOpIngestionPipeline called source={source_dir} rebuild={rebuild_index}"
        )
        return IngestionResult(documents_indexed=0, chunks_indexed=0)
