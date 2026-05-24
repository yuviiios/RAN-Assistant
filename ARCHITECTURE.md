# ARCHITECTURE.md

Complete architecture, workflow, phases, requirements, and tech stack for the
**Telecom RAN Copilot** — a multi-agent RAG system for Radio Access Networks.

---

## 1. Overview

### 1.1 Problem
Operations teams running 4G/5G RANs deal with three constant pains:

1. **Spec lookup.** 3GPP / O-RAN specs are tens of thousands of pages. Finding the
   one paragraph that defines a counter, a procedure, or a failure code burns
   engineer-hours.
2. **Root Cause Analysis.** When alarms storm and KPIs degrade, correlating
   symptoms to causes requires fusing live telemetry with tribal knowledge.
3. **KPI interpretation.** Threshold breaches need narrative explanations
   (what it means, why it matters, what to do) — not just red dots on a chart.

### 1.2 Solution
A modular, multi-agent Retrieval-Augmented Generation system that:

- Ingests 3GPP / O-RAN documents and operational logs into a hybrid index.
- Retrieves grounded context via BM25 + dense embeddings, then re-ranks.
- Routes queries through specialized agents (Retrieval, RCA, KPI, Response).
- Emits **citations + reasoning steps + confidence** with every response.
- Exposes a clean FastAPI surface and a React UI with chat, source panel,
  KPI dashboard, RCA cards, and a retrieval-trace visualization.

### 1.3 Goals / Non-goals

| Goals                                                  | Non-goals                              |
|--------------------------------------------------------|----------------------------------------|
| Source-grounded answers with citations + trace        | Free-form creative generation          |
| Hybrid retrieval (sparse + dense) + cross-encoder rerank | Real-time network control / closed-loop automation |
| Modular agents, swappable LLM and vector backends     | Multi-tenant SaaS hosting              |
| Local-first inference (Ollama / vLLM)                 | Replacing vendor OSS/BSS systems       |
| Production-style code, observability, evaluation     | Telco-grade SLA (99.999%)              |

---

## 2. Tech Stack

### 2.1 Backend

| Layer            | Choice                                  | Why                                         |
|------------------|-----------------------------------------|---------------------------------------------|
| Language         | Python 3.11+                            | Async, mature ML ecosystem                  |
| API framework    | FastAPI                                 | Async, OpenAPI, pydantic v2 native          |
| ASGI server      | Uvicorn (uvloop on Linux)               | Low overhead, well supported                |
| Data validation  | Pydantic v2 + pydantic-settings         | Strict contracts, env-driven config         |
| JSON             | orjson                                  | 2–4× stdlib JSON throughput                 |
| Logging          | loguru + stdlib intercept               | Structured, request-id ContextVar binding   |
| HTTP client      | httpx (async)                           | Talks to Ollama / vLLM / Qdrant             |

### 2.2 RAG Stack

| Layer            | Choice                                  | Notes                                       |
|------------------|-----------------------------------------|---------------------------------------------|
| Orchestration    | Custom thin layer over LangChain primitives | Avoid heavy framework lock-in               |
| Chunking         | Token-aware semantic chunker            | 600 tokens / 100 overlap, section-aware     |
| Tokenizer        | tiktoken                                | Stable, fast                                |
| Embeddings       | `BAAI/bge-small-en-v1.5` (default)      | 384-dim, strong on telecom-style technical text |
| Sparse retrieval | `rank-bm25`                             | In-memory BM25Okapi                         |
| Dense vector DB  | FAISS (default) or Qdrant               | FAISS for local/dev, Qdrant for filterable prod |
| Reranker         | `BAAI/bge-reranker-base` cross-encoder  | Sharpens top-k after fusion                 |
| Doc parsing      | pypdf, python-docx, beautifulsoup4      | PDF / DOCX / HTML inputs                    |

### 2.3 LLM Layer

| Option           | Model                                   | Use                                         |
|------------------|-----------------------------------------|---------------------------------------------|
| Ollama (default) | `llama3:8b-instruct` / `qwen2.5:7b` / `mistral:7b` | Local laptop / single GPU                   |
| vLLM             | Same families, served via OpenAI-compatible API | Multi-GPU, high throughput                  |
| Stub             | Deterministic fixture                   | CI / smoke tests                            |

The provider is selected via `LLM_PROVIDER` env var; the client is an async
adapter behind a single `LLMClient` interface.

### 2.4 Frontend

| Layer            | Choice                                  | Why                                         |
|------------------|-----------------------------------------|---------------------------------------------|
| Framework        | React 18                                | Ubiquitous, strong tooling                  |
| Build            | Vite                                    | Sub-second HMR                              |
| Styling          | TailwindCSS                             | Rapid UI iteration                          |
| State            | TanStack Query for server state         | Caching, retries, request dedup             |
| Charts           | Recharts                                | KPI series + threshold overlays             |
| Graph viz        | react-force-graph (optional)            | Topology / RCA causality view               |

### 2.5 Tooling & Infra

- Docker / docker-compose — API + Qdrant + Ollama
- Makefile (or PowerShell scripts) for common ops
- pytest + pytest-asyncio + httpx — once tests are added
- ruff + mypy (planned) for lint + types

---

## 3. High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                              React + Vite                              │
│  Chat │ Sources panel │ KPI dashboard │ RCA cards │ Retrieval trace    │
└──────────────────────────────┬─────────────────────────────────────────┘
                               │ HTTPS / JSON
┌──────────────────────────────▼─────────────────────────────────────────┐
│                          FastAPI (backend/app)                         │
│  Routes  →  Services  →  Agents  →  rag_pipeline.interfaces            │
│      Middleware: request-id, timing, CORS, structured logging          │
│      Errors:    AppError → {error:{code,message,details}}              │
└──────┬──────────────────────────┬─────────────────────────┬────────────┘
       │                          │                         │
┌──────▼──────┐         ┌─────────▼────────┐       ┌────────▼────────┐
│   Agents    │         │   RAG Pipeline   │       │   LLM Clients   │
│ ─────────── │         │ ──────────────── │       │ ─────────────── │
│ Retrieval   │◄────────┤ Hybrid Retriever │       │ Ollama / vLLM   │
│ RCA         │         │   ├ BM25         │       │ (async, OpenAI- │
│ KPI         │         │   └ Dense (FAISS │       │  compatible)    │
│ Response    │         │       /Qdrant)   │       └────────┬────────┘
│ Evaluation  │         │ Cross-Encoder    │                │
└─────────────┘         │ Reranker         │       ┌────────▼────────┐
                        │ Ingestion:       │       │  Local model    │
                        │  loader→chunker→ │       │  (GGUF / safe-  │
                        │  embedder→stores │       │   tensors)      │
                        └─────────┬────────┘       └─────────────────┘
                                  │
                  ┌───────────────▼───────────────┐
                  │  embeddings/  (FAISS index)   │
                  │  data/processed/  (chunks)    │
                  │  data/{teleqna,3gpp,oran}/    │
                  └───────────────────────────────┘
```

### 3.1 Layering rule
**Strict, one-way:** routes → services → agents → `rag_pipeline.interfaces`.
No service or agent imports a concrete retriever; the only seam is
`rag_pipeline/factory.py`. Breaking this rule blocks backend swaps
(FAISS↔Qdrant, BGE↔E5) — so it's enforced by code review.

---

## 4. Component Breakdown

### 4.1 `backend/app`
- **`main.py`** — `create_app()` factory, lifespan hook (configures logging,
  ensures dirs, logs retrieval config), CORS, ORJSON, middleware, error handlers, router mount at `/api/v1`.
- **`core/config.py`** — single `Settings` class (pydantic-settings),
  `@lru_cache`'d via `get_settings()`. All knobs (chunk size, top-k,
  embedding model, vector backend, LLM) live here.
- **`core/logging.py`** — loguru sink, request-id `ContextVar`, stdlib
  intercept (uvicorn/fastapi all flow through one formatter).
- **`core/middleware.py`** — `RequestContextMiddleware` (request-id,
  start/end logs, `x-response-time-ms`).
- **`core/exceptions.py` / `error_handlers.py`** — `AppError` hierarchy →
  `{error:{code,message,details}}` envelope. No raw `HTTPException`.
- **`schemas.py`** — every request/response contract. `Citation`,
  `ReasoningStep`, `RetrievedChunk` are shared across routes (chat, RCA, retrieval).
- **`api/routes/`** — `health`, `chat`, `retrieve`, `rca`, `kpi`, `ingest`. Each handler is ~5 lines: parse → service → return.
- **`services/`** — one per route. Each: owns timing, logs, calls an agent.
  All wired via `Depends(get_*_service)` with `@lru_cache` factories.

### 4.2 `agents/`
| Agent              | Responsibility                                                                 |
|--------------------|--------------------------------------------------------------------------------|
| `RetrievalAgent`   | Plans the retrieve, calls retrieval service, emits trace                       |
| `ResponseAgent`    | Composes grounded answer using LLM + retrieved chunks; attaches citations      |
| `RCAAgent`         | Aggregates alarms, queries KB for remediation context, generates hypotheses    |
| `KPIAgent`         | Threshold + statistical anomaly detection over KPI series, narrative summary   |
| `EvaluationAgent`  | Drives the evaluation harness over a labeled set                               |

`BaseAgent` provides `name`, `log`, and `trace()` (returns a fresh `AgentTrace`
that accumulates `ReasoningStep`s). The chat orchestrator concatenates
traces from multiple agents into the response.

### 4.3 `rag_pipeline/`
- **`interfaces.py`** — abstract types: `Document`, `Chunk`, `Chunker`,
  `Embedder`, `VectorStore`, `SparseRetriever`, `DenseRetriever`,
  `HybridRetriever`, `Reranker`, `IngestionPipeline`, `IngestionResult`.
- **`factory.py`** — wires concrete impls (currently NoOp).
- **`noop.py`** — boot-safe stand-ins.
- *(Step 2 adds:)* `chunking.py`, `embeddings.py`, `vector_stores/{faiss,qdrant}.py`,
  `retrievers/{bm25,dense,hybrid}.py`, `rerankers/cross_encoder.py`,
  `ingestion.py`, `loaders/{pdf,docx,html,txt}.py`.

### 4.4 `evaluation/`
- **`interfaces.py`** — `EvalSample`, `RetrievalMetrics`, `GenerationMetrics`,
  `EvalReport`, `Evaluator` ABC.
- *(Step 4 adds:)* `metrics.py` (MRR, Recall@k, Top-k, Faithfulness),
  `harness.py` (TeleQnA loader + runner).

### 4.5 `frontend/` *(step 5)*
Routes:
- `/chat` — message thread, source panel, retrieval trace drawer.
- `/kpi` — uploaded series + auto-detected anomalies + narrative.
- `/rca` — alarm timeline + hypothesis cards with confidence + actions.
- `/eval` — run reports (MRR/Recall/Top-k/Faithfulness) with charts.

---

## 5. Workflows (end-to-end data flow)

### 5.1 Chat / Q&A
```
User query
   │
   ▼  POST /api/v1/chat
ChatService.answer()
   │
   ├─► RetrievalAgent.run(query)
   │      └─ RetrievalService.retrieve()
   │            ├─ BM25Retriever.search()      (top 20)
   │            ├─ DenseRetriever.search()     (top 20, FAISS)
   │            ├─ Hybrid fusion (α=0.5)       (top 10)
   │            └─ CrossEncoderReranker        (top 5)
   │
   ├─► ResponseAgent.run(query, chunks)
   │      └─ LLMClient.complete(prompt, context, citation_format)
   │
   └─► Compose ChatResponse
         {answer, citations[], reasoning[], confidence, latency_ms}
```

### 5.2 Ingestion
```
POST /api/v1/ingest  (or:  python -m scripts.ingest --source ... --rebuild)
   │
   ▼
IngestionPipeline.run()
   ├─ DocumentLoader walks source_dir → list[Document]
   ├─ Chunker chunks each doc            → list[Chunk]
   ├─ Embedder.embed_documents (batched) → vectors
   ├─ VectorStore.upsert(chunks, vectors) + persist()
   └─ SparseRetriever.index(chunks) (rebuilt in-memory at boot, optionally pickled)
```

### 5.3 RCA
```
POST /api/v1/rca  {alarms[], kpi_window?, context?}
   │
   ▼
RCAAgent.run()
   ├─ Aggregate alarms (severity counts, top codes, time clustering)
   ├─ RetrievalService.retrieve("Probable causes for {top_codes}")
   ├─ LLMClient.complete(rca_prompt, context, alarms)
   └─ Emit hypotheses[]: {cause, confidence, evidence[], suggested_actions[]}
```

### 5.4 KPI Anomaly Analysis
```
POST /api/v1/kpi/analyze  {series[], thresholds?}
   │
   ▼
KPIAgent.run()
   ├─ Threshold scan + z-score / EWMA detection per series
   ├─ For each anomaly: pull contextual KB snippet (definition, impact)
   ├─ LLMClient.complete(kpi_prompt) for narrative
   └─ Return anomalies[] + narrative + citations
```

### 5.5 Evaluation
```
python -m scripts.evaluate --dataset teleqna --top-k 5
   │
   ▼
EvaluationAgent.run(samples, top_k)
   ├─ For each sample: retrieve top_k → compute MRR / Recall / Top-k
   ├─ For each sample: generate answer → Faithfulness via LLM-as-judge
   └─ Aggregate → EvalReport {retrieval, generation, notes}
```

---

## 6. Phases (delivery plan)

| Phase | Scope                                                                 | Output                          | Status      |
|-------|-----------------------------------------------------------------------|---------------------------------|-------------|
| **1. Scaffold**       | FastAPI app, config, logging, schemas, route + service stubs, agent base, pipeline interfaces, NoOp impls | API boots end-to-end            | ✅ Done     |
| **2. RAG core**       | Real loaders, semantic chunker, BGE embedder, FAISS store, BM25, hybrid fusion, cross-encoder reranker, real ingestion | Working retrieval over 3GPP corpus | ⏳ Next    |
| **3. LLM + agents**   | Async Ollama/vLLM client, prompt templates, ResponseAgent + RCAAgent + KPIAgent generation paths, citation formatter | Grounded answers with traces    | ⏳          |
| **4. Evaluation**     | TeleQnA loader, MRR/Recall/Top-k/Faithfulness metrics, eval harness + CLI, baseline numbers | Reproducible quality bar        | ⏳          |
| **5. Frontend**       | React/Vite/Tailwind shell, chat + sources + KPI + RCA + trace views   | Demo-ready UI                   | ⏳          |
| **6. Ops & polish**   | docker-compose, healthcheck, basic auth, structured access logs, CI smoke | Deployable artifact             | ⏳          |
| **7. Stretch**        | Knowledge graph, conversational memory, voice query, topology viz     | Optional differentiators        | Optional    |

---

## 7. Functional Requirements

| ID    | Requirement                                                                                          |
|-------|------------------------------------------------------------------------------------------------------|
| FR-1  | The system shall ingest PDF / DOCX / HTML / TXT documents from a configurable source directory.     |
| FR-2  | The system shall produce 600-token chunks with 100-token overlap, preserving section boundaries.    |
| FR-3  | The system shall persist a dense FAISS index and an in-memory BM25 index over the same chunk set.   |
| FR-4  | `POST /api/v1/retrieve` shall return top-k chunks with dense, sparse, hybrid, and rerank scores.    |
| FR-5  | `POST /api/v1/chat` shall return an answer, a list of citations, a reasoning trace, and confidence. |
| FR-6  | Every citation shall carry `chunk_id`, `document_id`, `page` (when known), `section` (when known), `score`, and `snippet`. |
| FR-7  | `POST /api/v1/rca` shall accept a list of alarms (and optional KPI window) and return ranked hypotheses with evidence and suggested actions. |
| FR-8  | `POST /api/v1/kpi/analyze` shall flag threshold breaches, classify severity, and produce a natural-language narrative. |
| FR-9  | `POST /api/v1/ingest` shall trigger a full or incremental rebuild of the indexes.                   |
| FR-10 | The evaluation harness shall compute MRR, Recall@k, Top-k Accuracy, and Faithfulness over a labeled set. |
| FR-11 | The frontend shall render chat, source panel, KPI dashboard, RCA cards, and a retrieval-trace view. |
| FR-12 | The LLM provider, embedding model, and vector backend shall each be swappable via env vars only.    |

---

## 8. Non-Functional Requirements

### 8.1 Performance
- **NFR-P1** — End-to-end chat p50 latency ≤ 3 s, p95 ≤ 6 s on a single GPU
  with a 7–8 B model and a corpus ≤ 100k chunks.
- **NFR-P2** — Retrieval-only p95 latency ≤ 400 ms (BM25 + FAISS + rerank top-5).
- **NFR-P3** — Ingestion throughput ≥ 200 chunks/sec on CPU embedding (BGE-small).

### 8.2 Scalability
- **NFR-S1** — Stateless API; horizontal scale by replicas behind a load balancer.
- **NFR-S2** — Vector backend swappable to Qdrant for >1 M chunks without code changes outside `rag_pipeline/factory.py`.
- **NFR-S3** — Async I/O end-to-end; CPU-bound work isolated via `asyncio.to_thread`.

### 8.3 Reliability
- **NFR-R1** — Health endpoint returns within 50 ms and never blocks on heavy components.
- **NFR-R2** — Graceful degradation: if reranker fails, return hybrid-only results with a warning in the trace.
- **NFR-R3** — Idempotent ingestion: re-ingesting the same document produces the same chunk IDs (content-hash based).

### 8.4 Observability
- **NFR-O1** — Every request gets an `x-request-id` (echoed) and a server-side timing header.
- **NFR-O2** — Structured logs with request-id correlation, component tag, and latency.
- **NFR-O3** — Per-stage retrieval timings (sparse, dense, fusion, rerank) emitted as part of the trace.

### 8.5 Security
- **NFR-Sec1** — Secrets only via env / `.env` (gitignored); never committed.
- **NFR-Sec2** — CORS allowlist driven by config; no wildcard in non-dev environments.
- **NFR-Sec3** — Input length bounds enforced by Pydantic schemas (query ≤ 4000 chars).
- **NFR-Sec4** — No outbound network calls outside the configured LLM and vector endpoints.

### 8.6 Maintainability
- **NFR-M1** — One-way layering enforced (route → service → agent → interface).
- **NFR-M2** — Concrete pipeline impls are reachable only through `rag_pipeline/factory.py`.
- **NFR-M3** — All public functions have type hints; all schemas use Pydantic v2.

### 8.7 Quality (RAG)
- **NFR-Q1** — MRR > 0.75 on TeleQnA dev split.
- **NFR-Q2** — Top-k Accuracy > 0.85 (k=5).
- **NFR-Q3** — Recall > 0.85.
- **NFR-Q4** — Faithfulness > 0.90 (LLM-as-judge with held-out rubric).

---

## 9. Datasets

| Dataset           | Use                                  | Notes                                       |
|-------------------|--------------------------------------|---------------------------------------------|
| TeleQnA           | Q&A evaluation (gold answers)        | Drives MRR / Recall / Top-k / Faithfulness  |
| 3GPP Release 16/18 | Primary knowledge base for retrieval | TS 38.xxx series, structured by section     |
| O-RAN WG specs     | Retrieval + RCA grounding            | E2, A1, O1 interface specs                  |
| Simu5G logs       | RCA + KPI demos (optional)           | Synthetic alarms + KPI traces               |

Raw documents land in `data/<source>/`; processed chunks + manifests in
`data/processed/`; vector indexes in `embeddings/`.

---

## 10. Configuration Surface

All driven by `.env` (see `.env.example`):

- App: `APP_ENV`, `LOG_LEVEL`, `API_HOST`, `API_PORT`, `CORS_ORIGINS`
- Paths: `DATA_DIR`, `INDEX_DIR`
- Embeddings: `EMBEDDING_MODEL`, `EMBEDDING_DEVICE`, `EMBEDDING_BATCH_SIZE`
- Reranker: `RERANKER_MODEL`, `RERANKER_DEVICE`
- Retrieval: `CHUNK_SIZE`, `CHUNK_OVERLAP`, `DENSE_TOP_K`, `SPARSE_TOP_K`,
  `HYBRID_TOP_K`, `RERANK_TOP_K`, `HYBRID_ALPHA`
- Vector store: `VECTOR_BACKEND`, `QDRANT_URL`, `QDRANT_COLLECTION`
- LLM: `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`

---

## 11. Deployment

### 11.1 Local dev
```powershell
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn backend.app.main:app --reload --port 8000
```

### 11.2 Container (planned)
- `docker/api.Dockerfile` — slim Python 3.11, app + deps.
- `docker/compose.yml` — `api`, `qdrant`, `ollama` services.
- Healthchecks bound to `GET /api/v1/health`.
- Volumes: `./embeddings`, `./data` mounted into the API container.

### 11.3 GPU notes
- Ollama on GPU: set `OLLAMA_NUM_PARALLEL` and pre-pull `LLM_MODEL`.
- vLLM: serve with `--tensor-parallel-size N`; client uses OpenAI-compatible API.

---

## 12. Risks & Mitigations

| Risk                                               | Mitigation                                                                 |
|----------------------------------------------------|----------------------------------------------------------------------------|
| Cold-start latency from loading embedder + reranker | Lazy load on first call, plus a `/warmup` endpoint hit during deploy.     |
| Hallucination on out-of-corpus questions           | Confidence threshold gates the answer; fall back to "no grounded sources".|
| Index drift after schema changes                   | Content-hash chunk IDs + a manifest in `data/processed/` for reproducibility. |
| LLM provider outage                                | `LLMClient` abstracts provider; switch via env var; `stub` provider for CI. |
| Long 3GPP PDFs blow up memory                      | Streaming PDF parse; chunker yields lazily.                                |

---

## 13. Future Extensions (post-hackathon)

- **Knowledge graph** of cells, neighbors, alarms, KPIs — fuse symbolic
  traversal with vector retrieval for RCA.
- **Conversational memory** with per-session summarization in a small KV store.
- **Voice query** via Whisper.cpp + a streaming WebSocket.
- **Network topology visualization** with anomaly overlays.
- **Closed-loop suggestions** — read-only at first, then guarded write actions
  via a config-management adapter.

---

## 14. Glossary

- **RAN** — Radio Access Network. The radio-side of a telecom network.
- **3GPP** — standards body for cellular telecommunications.
- **O-RAN** — Open RAN alliance specs (E2, A1, O1 interfaces).
- **KPI** — Key Performance Indicator (e.g., RRC Setup Success Rate).
- **RCA** — Root Cause Analysis.
- **MRR** — Mean Reciprocal Rank.
- **BM25** — Lexical retrieval scoring (Okapi BM25).
- **Cross-encoder** — Reranker that scores `(query, chunk)` jointly with full attention.
