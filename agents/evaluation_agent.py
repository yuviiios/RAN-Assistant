"""Evaluation agent — orchestrates retrieval + generation evaluation.

Skeleton: returns a zeroed report. Real metric computation lands in step 4.
"""
from __future__ import annotations

from agents.base import BaseAgent
from evaluation.interfaces import EvalReport, EvalSample, Evaluator


class EvaluationAgent(BaseAgent):
    name = "evaluation"

    def __init__(self, evaluator: Evaluator | None = None) -> None:
        super().__init__()
        self._evaluator = evaluator

    async def run(self, samples: list[EvalSample], top_k: int = 5) -> EvalReport:
        trace = self.trace()
        trace.add("plan", f"evaluating {len(samples)} samples at top_k={top_k}")

        if self._evaluator is None:
            trace.add("noop", "evaluator not wired yet — returning empty report")
            return EvalReport(notes="Evaluator not configured (step 4 pending).")

        report = await self._evaluator.evaluate(samples, top_k=top_k)
        trace.add(
            "done",
            f"MRR={report.retrieval.mrr:.3f} "
            f"Recall@k={report.retrieval.recall_at_k:.3f} "
            f"Top-k={report.retrieval.top_k_accuracy:.3f}",
        )
        return report
