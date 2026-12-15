"""Deterministic routing of bounded tasks between ULTRON core agents."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ultron.agents import AGENT_LABELS, AGENT_OPERATIONS


@dataclass(frozen=True)
class DelegatedTask:
    parent_agent: str
    target_agent: str
    operation: str
    input: dict[str, Any]


def build_delegation_plan(parent_agent: str, tasks: list[dict[str, Any]]) -> tuple[DelegatedTask, ...]:
    """Route each operation to its registered owner without executing it."""
    parent = parent_agent.upper() if isinstance(parent_agent, str) else ""
    if parent not in AGENT_OPERATIONS:
        raise ValueError("unknown ULTRON core agent")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks must be a non-empty list")

    owners = {
        operation: agent
        for agent, operations in AGENT_OPERATIONS.items()
        for operation in operations
    }
    plan: list[DelegatedTask] = []
    for task in tasks:
        if not isinstance(task, dict) or set(task) != {"operation", "input"}:
            raise ValueError("each delegated task must contain exactly operation and input")
        operation, task_input = task["operation"], task["input"]
        if not isinstance(operation, str) or not isinstance(task_input, dict):
            raise TypeError("delegated operation must be a string and input must be an object")
        target = owners.get(operation)
        if target is None:
            raise ValueError(f"unknown operation: {operation}")
        plan.append(DelegatedTask(parent, target, operation, task_input))
    return tuple(plan)


def make_delegated_issue_body(parent_issue: int, task: DelegatedTask) -> str:
    """Create an auditable child-issue contract linked to its trusted parent."""
    if type(parent_issue) is not int or parent_issue < 1:
        raise ValueError("parent issue number must be a positive integer")
    payload = {"operation": task.operation, "input": task.input}
    return (
        f"<!-- ULTRON_DELEGATED_FROM:{parent_issue} -->\n"
        f"Delegated by ULTRON {task.parent_agent} to {task.target_agent}. "
        "This child task was generated from a trusted parent issue.\n\n"
        f"```ultron-task\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```"
    )


def delegated_agent_label(task: DelegatedTask) -> str:
    """Select one existing capability label for the target core agent."""
    return AGENT_LABELS[task.target_agent][0]
