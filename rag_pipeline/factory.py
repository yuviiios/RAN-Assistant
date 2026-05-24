"""Factory functions wiring concrete pipeline components.

Step 1 returns NoOp implementations so the API boots end-to-end without
heavy ML dependencies. Step 2 swaps these for real chunker/embedder/retriever.
"""
from __future__ import annotations

from functools import lru_cache

from backend.app.core.config import get_settings
from rag_pipeline.interfaces import (
    HybridRetriever,
    IngestionPipeline,
    Reranker,
)
from rag_pipeline.noop import (
    NoOpHybridRetriever,
    NoOpIngestionPipeline,
    NoOpReranker,
)


@lru_cache
def build_hybrid_retriever() -> HybridRetriever:
    # Step 2: return HybridRetrieverImpl(BM25Retriever(...), DenseRetrieverImpl(...))
    return NoOpHybridRetriever()


@lru_cache
def build_reranker() -> Reranker | None:
    # Step 2: return CrossEncoderReranker(model=settings.reranker_model)
    _ = get_settings()
    return NoOpReranker()


@lru_cache
def build_ingestion_pipeline() -> IngestionPipeline:
    # Step 2: return IngestionPipelineImpl(loader, chunker, embedder, vector_store, sparse_index)
    return NoOpIngestionPipeline()
