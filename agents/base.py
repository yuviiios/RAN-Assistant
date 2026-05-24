"""Base classes / shared types for agents."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from backend.app.core.logging import get_logger
from backend.app.schemas import ReasoningStep


@dataclass
class AgentTrace:
    """Accumulator for a single agent's reasoning steps."""

    agent: str
    steps: list[ReasoningStep] = field(default_factory=list)

    def add(self, action: str, detail: str | None = None) -> None:
        self.steps.append(
            ReasoningStep(
                step=len(self.steps) + 1,
                agent=self.agent,
                action=action,
                detail=detail,
            )
        )


class BaseAgent(ABC):
    """Common scaffolding for all agents."""

    name: str = "base"

    def __init__(self) -> None:
        self.log = get_logger(f"agent.{self.name}")

    def trace(self) -> AgentTrace:
        return AgentTrace(agent=self.name)

    @abstractmethod
    async def run(self, *args, **kwargs):  # noqa: D401, ANN002, ANN003
        ...
