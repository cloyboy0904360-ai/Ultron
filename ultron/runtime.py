"""Public ULTRON task submission and bounded deterministic execution entrypoint."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from ultron.agents import TaskResult, execute_task
from ultron.agent_registry import get_agent, resolve_operation
from ultron.handoffs import verify_evidence
from ultron.monitoring import (
    RunEvidence,
    record_heartbeat,
    record_run_evidence,
)
from ultron.task_runtime import TaskRecord, TaskStatus, TaskStore


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    task_id: str
    agent_id: str
    status: TaskStatus
    output: dict[str, Any]
    attempt: int


def submit_task(
    store: TaskStore,
    agent_id: str,
    operation: str,
    input_data: dict[str, Any],
    idempotency_key: str | None = None,
) -> TaskRecord:
    """Validate and enqueue one task for a specific independent agent."""
    agent = get_agent(agent_id)
    resolve_operation(agent.agent_id, operation)
    key = idempotency_key or str(uuid.uuid4())
    return store.submit(agent.agent_id, operation, input_data, key)


def run_one(store: TaskStore, agent_id: str) -> ExecutionResult | None:
    """Run at most one task for the named agent and record its evidence."""
    agent = get_agent(agent_id)
    run_id = str(uuid.uuid4())
    started = datetime.now(UTC)
    record_heartbeat(store, agent.agent_id, run_id, "RUNNING", now=started)
    task = store.claim(agent.agent_id)
    if task is None:
        record_heartbeat(store, agent.agent_id, run_id, "IDLE", now=datetime.now(UTC))
        return None

    store.transition(task.task_id, TaskStatus.RUNNING, detail=f"worker run {run_id}")
    output: dict[str, Any]
    final_status: TaskStatus
    try:
        resolve_operation(agent.agent_id, task.operation)
        result: TaskResult = execute_task(agent.group, task.operation, task.input_data)
        output = result.output
        if result.status == "BLOCKED":
            final_status = TaskStatus.BLOCKED
            store.transition(
                task.task_id, final_status,
                detail="handler requires evidence that is not present",
            )
        else:
            store.transition(task.task_id, TaskStatus.VERIFYING, detail="handler returned output")
            evidence = {
                "operation": result.operation,
                "handler_status": result.status,
                "output": result.output,
            }
            verification = verify_evidence(evidence, ["operation", "handler_status", "output"])
            if verification.verified:
                final_status = TaskStatus.VERIFIED
                store.transition(
                    task.task_id, final_status,
                    detail="required execution evidence independently checked",
                )
            else:
                final_status = TaskStatus.BLOCKED
                store.transition(
                    task.task_id, final_status,
                    detail=f"missing evidence: {', '.join(verification.missing_evidence)}",
                )
    except (ValueError, TypeError, PermissionError, KeyError) as exc:
        output = {"error_type": type(exc).__name__, "error": str(exc)[:1000]}
        final_status = TaskStatus.FAILED
        current = store.get(task.task_id).status
        if TaskStatus.FAILED in {
            TaskStatus.FAILED if final_status in {TaskStatus.FAILED} else TaskStatus.PAUSED
        }:
            store.transition(task.task_id, TaskStatus.FAILED, detail=str(exc)[:500])

    finished = datetime.now(UTC)
    record_run_evidence(
        store,
        RunEvidence(
            task_id=task.task_id,
            agent_id=agent.agent_id,
            attempt=task.attempt,
            started_at=started.isoformat(),
            finished_at=finished.isoformat(),
            outcome=final_status.value,
            evidence_refs=(f"sqlite-task:{task.task_id}", f"run:{run_id}"),
        ),
    )
    record_heartbeat(
        store, agent.agent_id, run_id, final_status.value,
        last_successful_task=task.task_id if final_status is TaskStatus.VERIFIED else None,
        now=finished,
    )
    return ExecutionResult(
        task_id=task.task_id,
        agent_id=agent.agent_id,
        status=final_status,
        output=output,
        attempt=task.attempt,
    )
