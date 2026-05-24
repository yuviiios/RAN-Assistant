"""RCA agent — correlates alarms + KPI traces and proposes root causes.

Skeleton implementation: groups alarms by severity, retrieves remediation
context from the knowledge base, and stubs hypotheses. Real correlation
logic + LLM-driven reasoning lands in step 3.
"""
from __future__ import annotations

from collections import Counter

from agents.base import BaseAgent
from backend.app.schemas import (
    Citation,
    RCARequest,
    RCAResponse,
    RetrievalRequest,
    RootCauseHypothesis,
)


class RCAAgent(BaseAgent):
    name = "rca"

    def __init__(self, retrieval_service) -> None:  # noqa: ANN001
        super().__init__()
        self._retrieval = retrieval_service

    async def run(self, req: RCARequest) -> RCAResponse:
        trace = self.trace()
        sev_counts = Counter(a.severity for a in req.alarms)
        top_codes = Counter(a.alarm_code for a in req.alarms).most_common(3)
        trace.add(
            "ingest",
            f"alarms={len(req.alarms)} severities={dict(sev_counts)} "
            f"top_codes={top_codes}",
        )

        query = "Probable root causes for alarms: " + ", ".join(
            code for code, _ in top_codes
        )
        trace.add("retrieve", f"querying KB: {query!r}")
        retrieval = await self._retrieval.retrieve(
            RetrievalRequest(query=query, top_k=5, use_rerank=True)
        )

        citations = [
            Citation(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                document_title=c.metadata.get("title"),
                section=c.metadata.get("section"),
                page=c.metadata.get("page"),
                score=c.rerank_score or c.hybrid_score or 0.0,
                snippet=c.text[:300],
            )
            for c in retrieval.chunks
        ]

        hypotheses = [
            RootCauseHypothesis(
                cause=f"[stub] Probable cause linked to alarm code {code}",
                confidence=0.4,
                evidence=[f"alarm {code} occurred {n} time(s)"],
                suggested_actions=["Inspect cell config", "Check transport link", "Review recent changes"],
            )
            for code, n in top_codes
        ] or [
            RootCauseHypothesis(
                cause="No alarms supplied — unable to hypothesize a root cause.",
                confidence=0.0,
            )
        ]

        trace.add("hypothesize", f"generated {len(hypotheses)} hypotheses")

        return RCAResponse(
            summary=(
                f"Analyzed {len(req.alarms)} alarm(s); "
                f"{len(hypotheses)} candidate root cause(s) identified."
            ),
            hypotheses=hypotheses,
            citations=citations,
            reasoning=trace.steps,
            latency_ms=0.0,
        )
