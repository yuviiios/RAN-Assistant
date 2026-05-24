"""KPI service — wraps the KPIAgent."""
from __future__ import annotations

import time
from functools import lru_cache

from backend.app.core.logging import get_logger
from backend.app.schemas import KPIRequest, KPIResponse
from agents.kpi_agent import KPIAgent

log = get_logger("kpi")


class KPIService:
    def __init__(self, agent: KPIAgent) -> None:
        self._agent = agent

    async def analyze(self, req: KPIRequest) -> KPIResponse:
        t0 = time.perf_counter()
        result = await self._agent.run(req)
        result.latency_ms = (time.perf_counter() - t0) * 1000
        log.info(
            f"kpi series={len(req.series)} anomalies={len(result.anomalies)} "
            f"latency={result.latency_ms:.1f}ms"
        )
        return result


@lru_cache
def get_kpi_service() -> KPIService:
    return KPIService(agent=KPIAgent())
