"""Abstract interfaces for the RAG pipeline.

Concrete implementations land in step 2:
- chunking: SemanticChunker
- embeddings: BGEEmbedder
- retrievers: FAISSDenseRetriever, BM25Retriever, HybridRetriever
- reranker: CrossEncoderReranker
- ingestion: IngestionPipelineImpl

Agents and services depend ONLY on these interfaces — keeping pipeline
internals swappable (FAISS <-> Qdrant, BGE <-> E5, etc.).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, Sequence

from backend.app.schemas import RetrievedChunk


# ---------- Documents & chunks (pipeline-internal) ----------

@dataclass
class Document:
    """Raw document loaded from disk before chunking."""

    document_id: str
    source_path: str
    title: str | None = None
    text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Chunk:
    """A chunk produced by the chunker, ready for embedding."""

    chunk_id: str
    document_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class IngestionResult:
    documents_indexed: int
    chunks_indexed: int


# ---------- Pipeline interfaces ----------

class Chunker(Protocol):
    def chunk(self, doc: Document) -> list[Chunk]: ...


class Embedder(ABC):
    """Sentence-Transformer-compatible embedder abstraction."""

    @property
    @abstractmethod
    def dim(self) -> int: ...

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    @abstractmethod
    def embed_query(self, text: str) -> list[float]: ...


class VectorStore(ABC):
    """Persistent vector index (FAISS / Qdrant / etc.)."""

    @abstractmethod
    def upsert(self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]) -> None: ...

    @abstractmethod
    def search(
        self, vector: Sequence[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[tuple[Chunk, float]]: ...

    @abstractmethod
    def persist(self, path: Path) -> None: ...

    @abstractmethod
    def load(self, path: Path) -> None: ...


class SparseRetriever(ABC):
    """Lexical retrieval (BM25)."""

    @abstractmethod
    def index(self, chunks: Sequence[Chunk]) -> None: ...

    @abstractmethod
    def search(self, query: str, top_k: int) -> list[tuple[Chunk, float]]: ...


class DenseRetriever(ABC):
    """Vector-similarity retrieval over a VectorStore."""

    @abstractmethod
    async def search(
        self, query: str, top_k: int, filters: dict[str, Any] | None = None
    ) -> list[RetrievedChunk]: ...


class HybridRetriever(ABC):
    """Hybrid sparse+dense retrieval with score fusion."""

    @abstractmethod
    async def retrieve(
        self, query: str, top_k: int, filters: dict[str, Any] | None = None
    ) -> list[RetrievedChunk]: ...


class Reranker(ABC):
    """Cross-encoder reranking of candidate chunks."""

    @abstractmethod
    async def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_k: int
    ) -> list[RetrievedChunk]: ...


class IngestionPipeline(ABC):
    """Loads documents -> chunks -> embeds -> persists indexes."""

    @abstractmethod
    async def run(self, source_dir: Path, rebuild_index: bool) -> IngestionResult: ...
