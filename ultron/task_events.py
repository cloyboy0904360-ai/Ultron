"""Privacy-safe task lifecycle event creation and optional Make delivery."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from typing import Any

EVENT_TYPES = frozenset({
    "TASK_STARTED",
    "TASK_COMPLETED",
    "TASK_BLOCKED",
    "TASK_FAILED",
})
MAX_SUMMARY_CHARS = 500


def build_task_event(
    event_type: str,
    specialist_id: str,
    task_id: str,
    run_id: str,
    attempt: int,
    status: str,
    result_summary: str = "",
    evidence_ref: str = "",
    error_type: str = "",
) -> dict[str, Any]:
    """Build one bounded event; callers must supply non-sensitive summaries."""
    if event_type not in EVENT_TYPES:
        raise ValueError("unsupported task event type")
    if not specialist_id or not task_id or not run_id:
        raise ValueError("specialist_id, task_id and run_id are required")
    if type(attempt) is not int or attempt < 1:
        raise ValueError("attempt must be a positive integer")
    if not isinstance(status, str) or not status:
        raise ValueError("status must be a non-empty string")
    if not isinstance(result_summary, str) or len(result_summary) > MAX_SUMMARY_CHARS:
        raise ValueError("result_summary must be a string within the size limit")
    if not isinstance(evidence_ref, str) or len(evidence_ref) > 500:
        raise ValueError("evidence_ref must be a string within the size limit")
    if not isinstance(error_type, str) or len(error_type) > 100:
        raise ValueError("error_type must be a string within the size limit")
    return {
        "schema_version": 1,
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "agent_id": specialist_id,
        "task_id": str(task_id),
        "run_id": str(run_id),
        "attempt": attempt,
        "timestamp": datetime.now(tz=UTC).isoformat(),
        "status": status,
        "result_summary": result_summary,
        "evidence_ref": evidence_ref,
        "error_type": error_type,
        "external_actions_performed": False,
    }


def send_task_event(event: dict[str, Any], webhook_url: str | None = None) -> None:
    """Deliver one event to Make; never retries permanent HTTP errors."""
    endpoint = (webhook_url or os.environ.get("ULTRON_TASK_EVENTS_WEBHOOK_URL", "")).strip()
    if not endpoint:
        raise RuntimeError("ULTRON_TASK_EVENTS_WEBHOOK_URL is not configured")
    if not endpoint.startswith("https://hook.eu1.make.com/"):
        raise ValueError("task event endpoint must be an HTTPS Make webhook URL")
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(event, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status < 200 or response.status >= 300:
                raise RuntimeError(f"Make task event endpoint returned HTTP {response.status}")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Make task event endpoint returned HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise RuntimeError("Make task event delivery failed") from None
