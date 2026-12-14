"""One-shot GitHub Actions worker for one independent ULTRON agent."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from ultron.agent_registry import get_agent, resolve_operation
from ultron.agents import execute_task
from ultron.commands import parse_command
from ultron.github_queue import GitHubAPIError, GitHubQueue
from ultron.handoffs import verify_evidence

FENCE = chr(96) * 3
TASK_BLOCK = re.compile(re.escape(FENCE + "ultron-task") + r"\s*(\{.*?\})\s*" + re.escape(FENCE), re.DOTALL)
MAX_ATTEMPTS = 3
STALE_LEASE_MINUTES = 30


def utc_now() -> datetime:
    return datetime.now(tz=UTC)


def parse_task(body: str) -> tuple[str, dict[str, Any]]:
    match = TASK_BLOCK.search(body or "")
    if not match:
        raise ValueError("issue body must contain a fenced ultron-task JSON block")
    try:
        task = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid ultron-task JSON: {exc.msg}") from exc
    if not isinstance(task, dict) or set(task) != {"operation", "input"}:
        raise ValueError("task JSON must contain exactly operation and input")
    if not isinstance(task["operation"], str) or not isinstance(task["input"], dict):
        raise TypeError("operation must be a string and input must be an object")
    return task["operation"], task["input"]


def _marker(comment: dict[str, Any], prefix: str) -> dict[str, Any] | None:
    for line in comment.get("body", "").splitlines():
        if line.startswith(prefix):
            try:
                payload = line[len(prefix):].strip()
                if payload.endswith("-->"):
                    payload = payload[:-3].strip()
                return json.loads(payload)
            except json.JSONDecodeError:
                return None
    return None


class AgentWorker:
    def __init__(self, agent: str, queue: GitHubQueue):
        definition = get_agent(agent)
        self.agent = definition.agent_id
        self.group = definition.group
        self.queue = queue

    def _recover_stale_leases(self) -> None:
        for issue in self.queue.list_issues(self.agent, "running"):
            comments = self.queue.comments(issue["number"])
            leases = [(c, _marker(c, "<!-- ULTRON_LEASE ")) for c in comments]
            leases = [(c, data) for c, data in leases if data]
            if not leases:
                continue
            lease_comment, lease = leases[-1]
            run_id = lease.get("run_id")
            completed = any(
                (_marker(c, "<!-- ULTRON_RESULT ") or {}).get("run_id") == run_id
                for c in comments
            )
            if completed:
                continue
            issued = datetime.fromisoformat(lease_comment["created_at"])
            if utc_now() - issued > timedelta(minutes=STALE_LEASE_MINUTES):
                self.queue.set_status(issue, "ready")
                self.queue.add_comment(issue["number"],
                    f"<!-- ULTRON_RECOVERY -->\nExpired {self.agent} lease reclaimed after {STALE_LEASE_MINUTES} minutes. No completion evidence was found.")

    def run_once(self) -> dict[str, Any]:
        self._recover_stale_leases()
        issues = self.queue.list_issues(self.agent, "ready")
        if not issues:
            return {"agent": self.agent, "status": "IDLE", "processed": 0}
        issue = issues[0]
        number = issue["number"]
        comments = self.queue.comments(number)
        attempts = sum(1 for c in comments if "<!-- ULTRON_ATTEMPT " in c.get("body", ""))
        attempt = attempts + 1
        if attempt > MAX_ATTEMPTS:
            self.queue.set_status(issue, "failed")
            self.queue.add_comment(number, "ULTRON failed: maximum manual attempts exceeded.")
            return {"agent": self.agent, "status": "FAILED", "issue": number, "processed": 0}

        run_id = str(uuid.uuid4())
        lease = {"agent": self.agent, "run_id": run_id, "attempt": attempt, "issued_at": utc_now().isoformat()}
        self.queue.set_status(issue, "running")
        self.queue.add_comment(number,
            f"<!-- ULTRON_ATTEMPT {attempt} -->\n<!-- ULTRON_LEASE {json.dumps(lease, separators=(',', ':'))} -->\nULTRON {self.agent} acquired this task. Run: {run_id}.")

        try:
            command = parse_command(issue.get("body", ""))
            operation, task_input = parse_task(command.task)
            resolve_operation(self.agent, operation)
            result = execute_task(self.group, operation, task_input)
            command_evidence = {
                "commands": list(command.commands),
                "command_groups": list(command.command_groups),
                "mode": command.mode,
                "conflict_resolutions": list(command.conflict_resolutions),
                "conflict_directives": list(command.conflict_directives),
            }
            evidence = {
                "agent": self.agent, "issue": number, "run_id": run_id, "attempt": attempt,
                "command": command_evidence,
                "operation": result.operation, "status": result.status, "output": result.output,
                "completed_at": utc_now().isoformat(),
            }
            verification = verify_evidence(
                evidence,
                ["agent", "issue", "run_id", "operation", "status", "output", "completed_at"],
            )
            evidence["verification"] = {
                "verified": verification.verified,
                "missing_evidence": list(verification.missing_evidence),
            }
            encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":"))
            if len(encoded) > 6000:
                raise ValueError("task output exceeds the 6000-character evidence limit")
            self.queue.add_comment(number,
                f"<!-- ULTRON_COMMAND {json.dumps(command_evidence, separators=(',', ':'))} -->\n"
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': result.status})} -->\n"
                f"**ULTRON {self.agent} evidence**\n\n{FENCE}json\n{json.dumps(evidence, ensure_ascii=False, indent=2)}\n{FENCE}")
            verified = result.status == "COMPLETED" and verification.verified
            self.queue.set_status(issue, "verified" if verified else "blocked")
            return {"agent": self.agent, "status": result.status, "issue": number, "run_id": run_id}
        except (ValueError, TypeError, PermissionError, GitHubAPIError) as exc:
            failure = {
                "agent": self.agent, "issue": number, "run_id": run_id, "attempt": attempt,
                "status": "FAILED", "error_type": type(exc).__name__, "error": str(exc)[:1000],
                "failed_at": utc_now().isoformat(),
            }
            self.queue.add_comment(number,
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': 'FAILED'})} -->\n"
                f"**ULTRON {self.agent} failure report**\n\n{FENCE}json\n{json.dumps(failure, indent=2)}\n{FENCE}")
            self.queue.set_status(issue, "failed")
            return {"agent": self.agent, "status": "FAILED", "issue": number, "run_id": run_id}


def send_heartbeat(result: dict[str, Any], agent: str) -> None:
    """Report one agent run to GitHub Actions and an optional Make webhook."""
    endpoint = os.environ.get("ULTRON_HEARTBEAT_URL", "").strip()
    payload = {
        "agent": get_agent(agent).agent_id,
        "status": str(result.get("status", "FAILED")),
        "run_id": str(result.get("run_id", os.environ.get("GITHUB_RUN_ID", "unknown"))),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
        "observed_at": utc_now().isoformat(),
        "processed": int(result.get("processed", 1 if result.get("issue") else 0)),
    }
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as summary:
            summary.write(
                f"### ULTRON heartbeat: {payload['agent']}\n\n"
                f"- Status: {payload['status']}\n"
                f"- Run: {payload['run_id']}\n"
                f"- Observed: {payload['observed_at']}\n"
                f"- Tasks processed: {payload['processed']}\n\n"
            )
    if not endpoint:
        return
    if not endpoint.startswith("https://hook.eu1.make.com/"):
        raise ValueError("ULTRON_HEARTBEAT_URL must be an HTTPS Make webhook URL")
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                if response.status < 200 or response.status >= 300:
                    raise RuntimeError(f"heartbeat endpoint returned HTTP {response.status}")
                return
        except urllib.error.HTTPError as exc:
            if exc.code not in (408, 429) and not 500 <= exc.code <= 599:
                raise RuntimeError(f"heartbeat endpoint returned HTTP {exc.code}") from None
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
        if attempt < MAX_ATTEMPTS:
            time.sleep(0.5 * attempt)
    raise RuntimeError(
        f"heartbeat delivery failed after {MAX_ATTEMPTS} attempts "
        f"({type(last_error).__name__ if last_error else 'unknown error'})"
    ) from None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", required=True)
    args = parser.parse_args()
    try:
        result = AgentWorker(args.agent, GitHubQueue.from_environment()).run_once()
    except (GitHubAPIError, ValueError, TypeError, PermissionError, KeyError) as exc:
        result = {"agent": args.agent.upper(), "status": "FAILED", "error": str(exc)[:1000]}
    try:
        send_heartbeat(result, args.agent)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(json.dumps({"agent": args.agent.upper(), "status": "HEARTBEAT_FAILED", "error": str(exc)[:500]}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] != "FAILED" else 1


if __name__ == "__main__":
    sys.exit(main())
