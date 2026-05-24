"""Evaluation harness — MRR / Recall / Top-k Accuracy / Faithfulness.

Step 1: interface + dataclasses only. Step 4 wires real metrics over TeleQnA.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class EvalSample:
    question: str
    relevant_chunk_ids: list[str]
    expected_answer: str | None = None


@dataclass
class RetrievalMetrics:
    mrr: float = 0.0
    recall_at_k: float = 0.0
    top_k_accuracy: float = 0.0
    n_samples: int = 0


@dataclass
class GenerationMetrics:
    faithfulness: float = 0.0
    n_samples: int = 0


@dataclass
class EvalReport:
    retrieval: RetrievalMetrics = field(default_factory=RetrievalMetrics)
    generation: GenerationMetrics = field(default_factory=GenerationMetrics)
    notes: str = ""


class Evaluator(ABC):
    @abstractmethod
    async def evaluate(self, samples: list[EvalSample], top_k: int) -> EvalReport: ...
