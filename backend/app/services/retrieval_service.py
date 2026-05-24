"""Retrieval service — orchestrates the hybrid retriever + reranker.

Skeleton: returns an empty result set until the pipeline is wired in step 2.
"""
from __future__ import annotations

import time
from functools import lru_cache

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.schemas import RetrievalRequest, RetrievalResponse
from rag_pipeline.interfaces import HybridRetriever, Reranker
from rag_pipeline.factory import build_hybrid_retriever, build_reranker

log = get_logger("retrieval")


class RetrievalService:
    def __init__(self, retriever: HybridRetriever, reranker: Reranker | None) -> None:
        self._retriever = retriever
        self._reranker = reranker
        self._settings = get_settings()

    async def retrieve(self, req: RetrievalRequest) -> RetrievalResponse:
        t0 = time.perf_counter()
        top_k = req.top_k or self._settings.hybrid_top_k

        chunks = await self._retriever.retrieve(
            query=req.query, top_k=top_k, filters=req.filters
        )

        used_rerank = False
        if req.use_rerank and self._reranker is not None and chunks:
            chunks = await self._reranker.rerank(
                query=req.query,
                chunks=chunks,
                top_k=self._settings.rerank_top_k,
            )
            used_rerank = True

        latency = (time.perf_counter() - t0) * 1000
        log.info(
            f"retrieve query_len={len(req.query)} k={top_k} "
            f"hits={len(chunks)} rerank={used_rerank} latency={latency:.1f}ms"
        )
        return RetrievalResponse(
            query=req.query,
            chunks=chunks,
            latency_ms=latency,
            used_rerank=used_rerank,
        )


@lru_cache
def get_retrieval_service() -> RetrievalService:
    return RetrievalService(
        retriever=build_hybrid_retriever(),
        reranker=build_reranker(),
    )
