"""GitHub Issues-backed, idempotent agent-to-agent handoffs."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from typing import Any

from ultron.agent_registry import get_agent, resolve_operation

FENCE = chr(96) * 3


def create_handoff_issue(
    queue: Any,
    parent_issue: dict[str, Any],
    from_agent: str,
    to_agent: str,
    operation: str,
    input_data: dict[str, Any],
    reason: str,
    trace: list[str] | None = None,
    max_hops: int = 5,
) -> dict[str, Any]:
    """Create a durable child issue and notify its parent without duplicating handoffs."""
    source = get_agent(from_agent)
    target = get_agent(to_agent)
    labels = [
        label.get("name", "")
        for label in parent_issue.get("labels", [])
        if isinstance(label, dict)
    ]
    if f"agent:{source.agent_id}" not in labels:
        raise PermissionError("handoff source must own the parent issue")
    resolve_operation(target.agent_id, operation)
    if type(max_hops) is not int or max_hops < 1:
        raise ValueError("max_hops must be a positive integer")
    if not isinstance(input_data, dict) or not isinstance(reason, str) or not reason.strip():
        raise ValueError("handoff input must be an object and reason must be non-empty")

    if trace is None:
        match = re.search(
            r"<!-- ULTRON_HANDOFF_TRACE (\[.*?\]) -->",
            parent_issue.get("body", ""),
        )
        trace = json.loads(match.group(1)) if match else [source.agent_id]
    normalized_trace = [get_agent(agent).agent_id for agent in trace]
    if not normalized_trace or normalized_trace[-1] != source.agent_id:
        normalized_trace.append(source.agent_id)
    if target.agent_id in normalized_trace:
        raise ValueError("handoff cycle detected")
    if len(normalized_trace) >= max_hops:
        raise ValueError("maximum handoff depth exceeded")

    input_json = json.dumps(input_data, sort_keys=True, separators=(",", ":"))
    key_material = "|".join((
        str(parent_issue["number"]), source.agent_id, target.agent_id, operation, input_json
    ))
    key = hashlib.sha256(key_material.encode("utf-8")).hexdigest()
    marker = f"<!-- ULTRON_HANDOFF_KEY {key} -->"
    label = urllib.parse.quote(f"agent:{target.agent_id}", safe="")
    existing = queue._request(
        "GET", f"/issues?state=all&labels={label}&per_page=100"
    )
    for issue in existing:
        if marker in issue.get("body", ""):
            return issue

    child_trace = [*normalized_trace, target.agent_id]
    task = {"operation": operation, "input": input_data}
    body = (
        f"ULTRON handoff from {source.agent_id} (parent issue #{parent_issue['number']}).\n\n"
        f"Reason: {reason.strip()}\n\n"
        f"<!-- ULTRON_HANDOFF_TRACE {json.dumps(child_trace, separators=(',', ':'))} -->\n"
        f"{marker}\n\n"
        f"{FENCE}ultron-task\n{json.dumps(task, ensure_ascii=False, indent=2)}\n{FENCE}"
    )
    child = queue._request(
        "POST",
        "/issues",
        {
            "title": f"[ULTRON HANDOFF] {target.agent_id}: {operation}",
            "body": body,
            "labels": [f"agent:{target.agent_id}", "status:ready"],
        },
    )
    queue.set_status(parent_issue, "handoff")
    queue.add_comment(
        parent_issue["number"],
        f"ULTRON handed task to {target.agent_id} in issue #{child['number']}.",
    )
    return child
