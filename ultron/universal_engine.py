"""Universal, bounded task selection across ULTRON's five independent income streams.

The engine selects one globally highest-priority eligible issue per invocation.
It delegates execution to the existing safety-gated AgentWorker; it does not
create a new authority path or perform browser actions itself.
"""
from __future__ import annotations

from typing import Any, Protocol

from ultron.agents import AGENT_LABELS

# Each stream owns its own stream label and task history. Several streams may
# share a technical worker without sharing queue identity or state.
INCOME_STREAMS: dict[str, str] = {
    "business_turnaround_deals": "REVENUE",
    "digital_asset_recovery": "OPERATIONS",
    "quick_service_revenue": "REVENUE",
    "ecommerce_sales": "COMMERCE",
    "digital_products_content": "COMMERCE",
}

PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def _labels(issue: dict[str, Any]) -> list[str]:
    return [
        item.get("name", "")
        for item in issue.get("labels", [])
        if isinstance(item, dict)
    ]


def select_next_task(issues: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the highest-priority trusted READY issue with a valid stream/worker."""
    from ultron.github_queue import is_trusted_issue_author

    eligible: list[tuple[int, str, int, dict[str, Any]]] = []
    for issue in issues:
        if not isinstance(issue, dict) or issue.get("state", "open") != "open":
            continue
        if "pull_request" in issue or not is_trusted_issue_author(issue):
            continue

        labels = _labels(issue)
        streams = [label.removeprefix("stream:") for label in labels if label.startswith("stream:")]
        priorities = [label.removeprefix("priority:") for label in labels if label.startswith("priority:")]
        agents = [label for label in labels if label.startswith("agent:")]
        statuses = [label for label in labels if label.startswith("status:")]
        if len(streams) != 1 or len(priorities) != 1 or len(agents) != 1:
            continue
        stream = streams[0]
        priority = priorities[0]
        if stream not in INCOME_STREAMS or priority not in PRIORITY_RANK:
            continue
        if statuses != ["status:ready"]:
            continue
        worker = INCOME_STREAMS[stream]
        if agents[0] not in AGENT_LABELS[worker]:
            continue

        # ISO-8601 timestamps sort lexically when consistently UTC-formatted.
        created_at = str(issue.get("created_at", ""))
        number = issue.get("number")
        if not isinstance(number, int):
            continue
        enriched = dict(issue)
        enriched.update({"stream": stream, "priority": priority, "worker": worker})
        eligible.append((PRIORITY_RANK[priority], created_at, number, enriched))

    if not eligible:
        return None
    eligible.sort(key=lambda row: (row[0], row[1], row[2]))
    return eligible[0][3]


class BrowserSessionAdapter(Protocol):
    """Boundary implemented only by a user-authorized browser session provider."""

    def healthcheck(self) -> bool: ...


class BrowserAgentGateway:
    """Fail-closed browser boundary; no browser session is assumed or fabricated."""

    def __init__(self, adapter: BrowserSessionAdapter | None = None):
        self._adapter = adapter

    def status(self) -> dict[str, str]:
        if self._adapter is None:
            return {
                "status": "BLOCKED",
                "reason": "authorized_browser_session_not_configured",
            }
        try:
            connected = self._adapter.healthcheck()
        except (OSError, TimeoutError, ConnectionError, RuntimeError):
            connected = False
        if not connected:
            return {"status": "BLOCKED", "reason": "browser_session_healthcheck_failed"}
        return {"status": "READY", "reason": "authorized_browser_session_available"}

    def require_session(self) -> BrowserSessionAdapter:
        state = self.status()
        if state["status"] != "READY":
            raise PermissionError(state["reason"])
        assert self._adapter is not None
        return self._adapter


class UniversalTaskEngine:
    """One-task-at-a-time orchestrator over the existing safety-gated workers."""

    def __init__(self, queue: Any):
        self.queue = queue

    def select(self) -> dict[str, Any] | None:
        candidates: list[dict[str, Any]] = []
        for worker in sorted(set(INCOME_STREAMS.values())):
            candidates.extend(self.queue.list_issues(worker, "ready"))
        return select_next_task(candidates)

    def run_once(self, dry_run: bool = True) -> dict[str, Any]:
        selected = self.select()
        if selected is None:
            return {"status": "IDLE", "processed": 0}
        from ultron.worker import AgentWorker

        result = AgentWorker(selected["worker"], self.queue).run_once(
            dry_run=dry_run, issue_number=selected["number"]
        )
        return {
            **result,
            "stream": selected["stream"],
            "priority": selected["priority"],
            "selected_by": "universal_priority_engine",
        }
