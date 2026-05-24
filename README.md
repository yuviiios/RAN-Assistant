# Telecom RAN Copilot

Domain-specific multi-agent RAG system for Telecom Radio Access Networks.

Capabilities:
- Telecom document Q&A grounded in 3GPP / O-RAN sources
- Root Cause Analysis (RCA) over alarms + KPI traces
- KPI anomaly interpretation with threshold reasoning
- Explainable responses with citations, evidence, and reasoning chains
- Hybrid retrieval (BM25 + dense) with cross-encoder reranking
- Multi-agent orchestration (Retrieval, RCA, KPI, Response, Evaluation)

## Layout

```
.
├── backend/            FastAPI app (routes, schemas, services)
├── frontend/           React + Vite + Tailwind (added in a later step)
├── agents/             Modular agent definitions
├── rag_pipeline/       Chunking, embeddings, retrievers, reranker, ingestion
├── evaluation/         MRR / Recall / Top-k / Faithfulness harness
├── embeddings/         Persisted vector indexes
├── scripts/            CLI utilities (ingest, eval, build_index)
├── notebooks/          Exploratory analysis
├── docker/             Containerization
└── data/
    ├── teleqna/
    ├── 3gpp_docs/
    ├── oran_logs/
    └── processed/
```

## Status

Step 1 complete: backend scaffold, configuration, logging, route stubs,
and pipeline interfaces. Real retrieval/agent logic lands in subsequent steps.

## Quickstart (dev)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn backend.app.main:app --reload --port 8000
```

Open http://localhost:8000/docs for the OpenAPI UI.
