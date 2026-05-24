"""Pydantic v2 schemas — request/response contracts for the API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------- Common ----------

class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    app: str
    env: str
    version: str = "0.1.0"
    timestamp: datetime


class Citation(BaseModel):
    """A single source-grounded citation surfaced to the UI."""

    chunk_id: str
    document_id: str
    document_title: str | None = None
    section: str | None = None
    page: int | None = None
    score: float = Field(..., description="Final (post-rerank) relevance score")
    snippet: str


class ReasoningStep(BaseModel):
    """One step of the agent's reasoning trace shown in the UI."""

    step: int
    agent: str
    action: str
    detail: str | None = None


# ---------- Retrieval ----------

class RetrievalRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int | None = Field(None, ge=1, le=50)
    use_rerank: bool = True
    filters: dict[str, Any] | None = None


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    text: str
    dense_score: float | None = None
    sparse_score: float | None = None
    hybrid_score: float | None = None
    rerank_score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalResponse(BaseModel):
    query: str
    chunks: list[RetrievedChunk]
    latency_ms: float
    used_rerank: bool


# ---------- Chat / QA ----------

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    session_id: str | None = None
    top_k: int | None = Field(None, ge=1, le=20)
    include_trace: bool = True


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    confidence: float | None = None
    latency_ms: float
    session_id: str | None = None


# ---------- RCA ----------

class AlarmEvent(BaseModel):
    timestamp: datetime
    cell_id: str | None = None
    alarm_code: str
    severity: Literal["critical", "major", "minor", "warning", "info"] = "major"
    description: str | None = None


class RCARequest(BaseModel):
    alarms: list[AlarmEvent]
    kpi_window: dict[str, list[float]] | None = None
    context: str | None = None


class RootCauseHypothesis(BaseModel):
    cause: str
    confidence: float
    evidence: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)


class RCAResponse(BaseModel):
    summary: str
    hypotheses: list[RootCauseHypothesis]
    citations: list[Citation] = Field(default_factory=list)
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    latency_ms: float


# ---------- KPI ----------

class KPISeries(BaseModel):
    name: str
    unit: str | None = None
    timestamps: list[datetime]
    values: list[float]


class KPIRequest(BaseModel):
    series: list[KPISeries]
    cell_id: str | None = None
    thresholds: dict[str, float] | None = None


class KPIAnomaly(BaseModel):
    kpi: str
    timestamp: datetime
    value: float
    threshold: float | None = None
    severity: Literal["critical", "major", "minor", "warning"]
    explanation: str


class KPIResponse(BaseModel):
    anomalies: list[KPIAnomaly]
    narrative: str
    citations: list[Citation] = Field(default_factory=list)
    latency_ms: float


# ---------- Ingestion ----------

class IngestRequest(BaseModel):
    source_dir: str | None = None
    rebuild_index: bool = False


class IngestResponse(BaseModel):
    documents_indexed: int
    chunks_indexed: int
    duration_ms: float
    index_path: str
