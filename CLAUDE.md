# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Telecom RAN Copilot — multi-agent RAG system for Radio Access Networks. Domain-specific Q&A over 3GPP / O-RAN, RCA over alarms, KPI anomaly interpretation, with citation-grounded responses and a reasoning trace exposed to the UI.

## Commands

```powershell
# Setup (Windows / PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env

# Run the API (auto-reload, structured loguru output)
uvicorn backend.app.main:app --reload --port 8000
# OpenAPI UI: http://localhost:8000/docs

# CLI ingest (drives the same pipeline as POST /api/v1/ingest)
python -m scripts.ingest --source ./data/3gpp_docs --rebuild
```

No test runner, linter, or formatter is configured yet. When adding tests, prefer `pytest` + `pytest-asyncio` and place them under `tests/` mirroring the package layout.

## Architecture (the parts that span files)

**Layering is strict — do not let route handlers reach into the pipeline directly.**

```
HTTP route  →  Service        →  Agent           →  rag_pipeline.interfaces
(thin)         (DI + timing)     (reasoning)        (abstract; impl swappable)
```

- `backend/app/api/routes/` — thin FastAPI handlers; parse + delegate, nothing else.
- `backend/app/services/` — one service per route. Each has a `get_*_service()` `@lru_cache` factory used as a FastAPI `Depends`. Services own latency timing and call agents.
- `agents/` — single-purpose units with `async def run(...)`. They emit `ReasoningStep`s via `BaseAgent.trace()`; the chat orchestrator concatenates traces from multiple agents into the response.
- `rag_pipeline/interfaces.py` — the **only** thing services/agents are allowed to depend on for retrieval. Concrete implementations are wired through `rag_pipeline/factory.py`.
- `rag_pipeline/noop.py` — boot-safe stand-ins so the API runs without ML dependencies loaded. Real chunker / embedder / FAISS / BM25 / cross-encoder land in step 2 by changing only `factory.py`.

**Why the abstraction:** swapping FAISS↔Qdrant or BGE↔E5 must be a factory change, never a refactor. If you find yourself importing a concrete retriever from a service or agent, you've broken the layering.

## Contracts that cross the system

- `ReasoningStep` and `Citation` (in `backend/app/schemas.py`) are first-class response fields, not optional metadata. The frontend retrieval-trace and source panels read these directly. Any new agent must populate both.
- `RetrievedChunk` carries `dense_score`, `sparse_score`, `hybrid_score`, `rerank_score` — preserve all four when you add a real retriever; the UI surfaces the retrieval trace.
- All endpoints return `latency_ms`. Services compute it; don't push timing into agents.

## Configuration & observability

- All config goes through `backend/app/core/config.py` (`pydantic-settings`, `.env`-driven, `@lru_cache` singleton via `get_settings()`). Don't read `os.environ` directly.
- `backend/app/core/logging.py` configures loguru and binds a per-request `x-request-id` via a `ContextVar`. Uvicorn/FastAPI stdlib loggers are intercepted into the same sink. Use `get_logger("component.name")` rather than the stdlib `logging` module.
- `RequestContextMiddleware` adds `x-request-id` and `x-response-time-ms` to every response. Don't add ad-hoc timing middleware.
- Errors must be raised as subclasses of `AppError` (`backend/app/core/exceptions.py`) — the global handler converts them to the structured `{error: {code, message, details}}` envelope. Don't `raise HTTPException` directly.

## Async discipline

Endpoints, services, and pipeline interfaces are all `async def`. CPU-bound ML work (embedding, reranking) must be wrapped with `asyncio.to_thread` so the event loop stays responsive — do this inside the concrete pipeline implementation, not in the service layer.

## Working incrementally

The build is sequenced (see `README.md`). Step 1 (scaffold + interfaces) is complete. Step 2 swaps NoOp pipeline components for real ones via `rag_pipeline/factory.py`. Don't generate the whole stack at once — build one module, verify it boots, then move on.
