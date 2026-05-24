"""Ingestion service — drives the ingest pipeline.

Skeleton: counts source files; real chunking + embedding is wired in step 2.
"""
from __future__ import annotations

import time
from functools import lru_cache
from pathlib import Path

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.schemas import IngestRequest, IngestResponse
from rag_pipeline.factory import build_ingestion_pipeline
from rag_pipeline.interfaces import IngestionPipeline

log = get_logger("ingest")


class IngestService:
    def __init__(self, pipeline: IngestionPipeline) -> None:
        self._pipeline = pipeline
        self._settings = get_settings()

    async def ingest(self, req: IngestRequest) -> IngestResponse:
        t0 = time.perf_counter()
        source_dir = Path(req.source_dir) if req.source_dir else self._settings.data_dir
        log.info(f"ingest start source={source_dir} rebuild={req.rebuild_index}")

        result = await self._pipeline.run(
            source_dir=source_dir,
            rebuild_index=req.rebuild_index,
        )
        latency = (time.perf_counter() - t0) * 1000
        log.info(
            f"ingest done docs={result.documents_indexed} "
            f"chunks={result.chunks_indexed} latency={latency:.1f}ms"
        )
        return IngestResponse(
            documents_indexed=result.documents_indexed,
            chunks_indexed=result.chunks_indexed,
            duration_ms=latency,
            index_path=str(self._settings.index_dir.resolve()),
        )


@lru_cache
def get_ingest_service() -> IngestService:
    return IngestService(pipeline=build_ingestion_pipeline())
