"""Traceable, bounded agent-to-agent task handoffs."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from ultron.agent_registry import get_agent, resolve_operation
from ultron.task_runtime import TaskRecord, TaskStatus, TaskStore


@dataclass(frozen=True, slots=True)
class HandoffRequest:
    parent_task_id: str
    from_agent: str
    to_agent: str
    operation: str
    input_data: dict[str, Any]
    reason: str


@dataclass(frozen=True, slots=True)
class VerificationResult:
    verified: bool
    missing_evidence: tuple[str, ...]


def verify_evidence(
    evidence: dict[str, Any],
    required_evidence: list[str] | tuple[str, ...],
) -> VerificationResult:
    """Verify named evidence keys exist and contain a non-empty value."""
    missing = tuple(
        key for key in required_evidence
        if key not in evidence or evidence[key] is None or evidence[key] == ""
    )
    return VerificationResult(verified=not missing, missing_evidence=missing)


def create_handoff(
    store: TaskStore,
    request: HandoffRequest,
    max_hops: int = 5,
) -> TaskRecord:
    """Create a child task with a persisted trace; reject loops and excess depth."""
    if type(max_hops) is not int or max_hops < 1:
        raise ValueError("max_hops must be a positive integer")
    parent = store.get(request.parent_task_id)
    source = get_agent(request.from_agent)
    target = get_agent(request.to_agent)
    if source.agent_id != parent.agent_id:
        raise PermissionError("handoff source must own the parent task")
    if parent.status is not TaskStatus.RUNNING:
        raise ValueError("parent task must be RUNNING before handoff")
    resolve_operation(target.agent_id, request.operation)
    if source.agent_id == target.agent_id:
        raise ValueError("self-handoffs are not allowed")
    if not isinstance(request.reason, str) or not request.reason.strip():
        raise ValueError("handoff reason must be a non-empty string")

    with sqlite3.connect(store.path, timeout=10) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_handoffs (
                child_task_id TEXT PRIMARY KEY,
                parent_task_id TEXT NOT NULL,
                from_agent TEXT NOT NULL,
                to_agent TEXT NOT NULL,
                reason TEXT NOT NULL,
                trace_json TEXT NOT NULL
            )
            """
        )
        row = db.execute(
            "SELECT trace_json FROM agent_handoffs WHERE child_task_id = ?",
            (parent.task_id,),
        ).fetchone()
    trace = json.loads(row[0]) if row else [source.agent_id]
    if target.agent_id in trace:
        raise ValueError("handoff cycle detected")
    if len(trace) >= max_hops:
        raise ValueError("maximum handoff depth exceeded")
    next_trace = [*trace, target.agent_id]
    key = f"handoff:{request.parent_task_id}:{target.agent_id}:{request.operation}"
    child = store.submit(
        target.agent_id, request.operation, request.input_data, key
    )
    with sqlite3.connect(store.path, timeout=10) as db:
        db.execute(
            """
            INSERT OR IGNORE INTO agent_handoffs
            (child_task_id, parent_task_id, from_agent, to_agent, reason, trace_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                child.task_id, request.parent_task_id, source.agent_id,
                target.agent_id, request.reason.strip(),
                json.dumps(next_trace, separators=(",", ":")),
            ),
        )
    store.transition(
        request.parent_task_id,
        TaskStatus.HANDOFF,
        detail=f"handed off to {target.agent_id}: {request.reason.strip()}",
    )
    return child
