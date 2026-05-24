"""RCA service — wraps the RCAAgent."""
from __future__ import annotations

import time
from functools import lru_cache

from backend.app.core.logging import get_logger
from backend.app.schemas import RCARequest, RCAResponse
from agents.rca_agent import RCAAgent

log = get_logger("rca")


class RCAService:
    def __init__(self, agent: RCAAgent) -> None:
        self._agent = agent

    async def analyze(self, req: RCARequest) -> RCAResponse:
        t0 = time.perf_counter()
        result = await self._agent.run(req)
        result.latency_ms = (time.perf_counter() - t0) * 1000
        log.info(
            f"rca alarms={len(req.alarms)} hypotheses={len(result.hypotheses)} "
            f"latency={result.latency_ms:.1f}ms"
        )
        return result


@lru_cache
def get_rca_service() -> RCAService:
    from backend.app.services.retrieval_service import get_retrieval_service

    return RCAService(agent=RCAAgent(get_retrieval_service()))
