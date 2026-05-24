"""FastAPI route registry."""
from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.routes import chat, health, ingest, kpi, rca, retrieval

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(retrieval.router, prefix="/retrieve", tags=["retrieval"])
api_router.include_router(rca.router, prefix="/rca", tags=["rca"])
api_router.include_router(kpi.router, prefix="/kpi", tags=["kpi"])
api_router.include_router(ingest.router, prefix="/ingest", tags=["ingest"])
