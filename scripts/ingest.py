"""CLI: build the corpus index from local documents.

    python -m scripts.ingest --source ./data/3gpp_docs --rebuild
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from backend.app.core.logging import configure_logging, get_logger
from rag_pipeline.factory import build_ingestion_pipeline


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Ingest documents into the RAG index.")
    p.add_argument("--source", type=Path, default=Path("./data"), help="Source directory")
    p.add_argument("--rebuild", action="store_true", help="Drop existing index first")
    return p.parse_args()


async def _main() -> None:
    configure_logging()
    log = get_logger("scripts.ingest")
    args = _parse_args()

    pipeline = build_ingestion_pipeline()
    log.info(f"ingesting source={args.source} rebuild={args.rebuild}")
    result = await pipeline.run(source_dir=args.source, rebuild_index=args.rebuild)
    log.info(
        f"done docs={result.documents_indexed} chunks={result.chunks_indexed}"
    )


if __name__ == "__main__":
    asyncio.run(_main())
