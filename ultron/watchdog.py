"""Read-only watchdog for the sixteen scheduled GitHub Actions workers."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

from ultron.agent_registry import AGENTS


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(UTC)


def evaluate_agent_jobs(
    jobs: list[dict[str, Any]],
    now: datetime | None = None,
    stale_after_seconds: int = 2700,
) -> dict[str, dict[str, str | None]]:
    """Return one health status per agent from the newest matching job."""
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("watchdog clock must be timezone-aware")
    if type(stale_after_seconds) is not int or stale_after_seconds < 1:
        raise ValueError("stale_after_seconds must be a positive integer")
    latest: dict[str, tuple[datetime, dict[str, Any]]] = {}
    for job in jobs:
        name = str(job.get("name", "")).lower()
        if not name.endswith(" agent"):
            continue
        agent_id = name.removesuffix(" agent")
        if agent_id not in AGENTS:
            continue
        observed = _parse_time(job.get("completed_at")) or _parse_time(job.get("started_at"))
        if observed is None:
            continue
        if agent_id not in latest or observed > latest[agent_id][0]:
            latest[agent_id] = (observed, job)

    report: dict[str, dict[str, str | None]] = {}
    for agent_id in AGENTS:
        if agent_id not in latest:
            report[agent_id] = {"status": "UNKNOWN", "last_seen": None, "conclusion": None}
            continue
        observed, job = latest[agent_id]
        age = (current.astimezone(UTC) - observed).total_seconds()
        state = str(job.get("status", ""))
        conclusion = job.get("conclusion")
        if age < 0 or age > stale_after_seconds:
            health = "STALE"
        elif state in {"queued", "in_progress"}:
            health = "RUNNING"
        elif conclusion == "success":
            health = "ONLINE"
        else:
            health = "FAILED"
        report[agent_id] = {
            "status": health,
            "last_seen": observed.isoformat(),
            "conclusion": str(conclusion) if conclusion is not None else None,
        }
    return report


def _github_get(url: str, token: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ULTRON-agent-watchdog",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
        raise RuntimeError(f"GitHub Actions health query failed: {type(exc).__name__}") from None


def fetch_agent_health(
    token: str,
    repository: str,
    api_url: str = "https://api.github.com",
) -> dict[str, dict[str, str | None]]:
    if not token or "/" not in repository:
        raise ValueError("GITHUB_TOKEN and owner/repository are required")
    base = api_url.rstrip("/")
    runs = _github_get(
        f"{base}/repos/{repository}/actions/workflows/agent-runtime.yml/runs?per_page=10",
        token,
    ).get("workflow_runs", [])
    jobs: list[dict[str, Any]] = []
    for run in runs:
        if run.get("event") not in {"schedule", "workflow_dispatch"}:
            continue
        jobs_url = run.get("jobs_url")
        if jobs_url:
            jobs.extend(_github_get(f"{jobs_url}?per_page=100", token).get("jobs", []))
    return evaluate_agent_jobs(jobs)


def render_report(report: dict[str, dict[str, str | None]]) -> str:
    lines = ["# ULTRON agent health", "", "| Agent | Status | Last heartbeat |", "|---|---|---|"]
    for agent_id in AGENTS:
        item = report[agent_id]
        lines.append(f"| {agent_id} | {item['status']} | {item['last_seen'] or 'No run found'} |")
    counts: dict[str, int] = {}
    for item in report.values():
        status = str(item["status"])
        counts[status] = counts.get(status, 0) + 1
    lines.extend(["", "Status totals: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))])
    return "\n".join(lines) + "\n"


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN", "")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    try:
        report = fetch_agent_health(
            token, repository, os.environ.get("GITHUB_API_URL", "https://api.github.com")
        )
    except (RuntimeError, ValueError) as exc:
        print(json.dumps({"status": "WATCHDOG_FAILED", "error": str(exc)}))
        return 2
    rendered = render_report(report)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as summary:
            summary.write(rendered)
    print(rendered)
    return 0 if all(item["status"] in {"ONLINE", "RUNNING"} for item in report.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
