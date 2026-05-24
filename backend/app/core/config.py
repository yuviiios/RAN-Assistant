"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "telecom-ran-copilot"
    app_env: Literal["dev", "staging", "prod"] = "dev"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Paths
    data_dir: Path = Path("./data")
    index_dir: Path = Path("./embeddings")

    # Embeddings
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_device: str = "cpu"
    embedding_batch_size: int = 32

    # Reranker
    reranker_model: str = "BAAI/bge-reranker-base"
    reranker_device: str = "cpu"

    # Retrieval
    chunk_size: int = 600
    chunk_overlap: int = 100
    dense_top_k: int = 20
    sparse_top_k: int = 20
    hybrid_top_k: int = 10
    rerank_top_k: int = 5
    hybrid_alpha: float = 0.5

    # Vector store
    vector_backend: Literal["faiss", "qdrant"] = "faiss"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "telecom_chunks"

    # LLM
    llm_provider: Literal["ollama", "openai", "vllm", "stub"] = "ollama"
    llm_model: str = "llama3:8b"
    llm_base_url: str = "http://localhost:11434"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 1024

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def is_dev(self) -> bool:
        return self.app_env == "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
