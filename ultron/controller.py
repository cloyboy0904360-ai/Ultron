"""Bounded coordinator for the sixteen ULTRON role workers."""
from __future__ import annotations

from datetime import UTC, datetime
import uuid
from collections.abc import Iterable, Mapping
from typing import Any

from ultron.worker import AgentWorker
from ultron.github_queue import GitHubAPIError

from ultron.agents import AGENT_OPERATIONS


RECOVERABLE_AGENT_ERRORS = (
    GitHubAPIError,
    OSError,
    TimeoutError,
    RuntimeError,
)


class Controller:
    """Run one bounded pass across the configured role workers."""

    def __init__(self, queue: Any, agents: Mapping[str, Any] | Iterable[str] | None = None):
        self.queue = queue
        if agents is None:
            names = list(AGENT_OPERATIONS)
        elif isinstance(agents, Mapping):
            names = list(agents)
        else:
            names = list(agents)

        normalized = [name.upper() for name in names]
        unknown = [name for name in normalized if name not in AGENT_OPERATIONS]
        if unknown:
            raise ValueError(f"unknown agent: {unknown[0]}")
        if len(set(normalized)) != len(normalized):
            raise ValueError("agent roster must not contain duplicates")
        self.agents = normalized

    def health(self) -> dict[str, Any]:
        return {
            "status": "READY",
            "agent_count": len(self.agents),
            "agents": list(self.agents),
            "queue_backend": "github_issues",
            "cycle_bounded": True,
        }

    def run_cycle(self, max_tasks_per_agent: int = 1) -> dict[str, Any]:
        if type(max_tasks_per_agent) is not int or max_tasks_per_agent < 1:
            raise ValueError("max_tasks_per_agent must be a positive integer")

        cycle_id = str(uuid.uuid4())
        started_at = datetime.now(tz=UTC).isoformat()
        outcomes: list[dict[str, Any]] = []

        # The current worker contract processes one task per invocation.
        # Clamp the requested limit so one cycle remains bounded.
        for agent in self.agents:
            try:
                result = AgentWorker(agent, self.queue).run_once()
                outcomes.append({
                    "agent": agent,
                    "status": result.get("status", "FAILED"),
                    "processed": result.get("processed", 1 if result.get("issue") else 0),
                    "issue": result.get("issue"),
                    "run_id": result.get("run_id"),
                })
            except RECOVERABLE_AGENT_ERRORS as exc:
                outcomes.append({
                    "agent": agent,
                    "status": "FAILED",
                    "processed": 0,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:500],
                })

        failed = any(item["status"] in {"FAILED", "BLOCKED"} for item in outcomes)
        completed_at = datetime.now(tz=UTC).isoformat()
        return {
            "cycle_id": cycle_id,
            "status": "PARTIAL" if failed else "COMPLETED",
            "started_at": started_at,
            "completed_at": completed_at,
            "agent_count": len(outcomes),
            "agents": outcomes,
        }
