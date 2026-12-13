"""One-shot GitHub Actions worker entry point for one ULTRON agent."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
import uuid
from datetime import UTC, datetime, timedelta, timedelta
from typing import Any

from ultron.agents import AGENT_OPERATIONS, execute_task
from ultron.commands import parse_command
from ultron.github_queue import GitHubAPIError, GitHubQueue
from ultron.knowledge import KnowledgeStore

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
        self.agent = agent.upper()
        self.queue = queue
        if self.agent not in AGENT_OPERATIONS:
            raise ValueError("unknown ULTRON agent")

    def _read_shared_context(self) -> dict[str, Any]:
        configured_issue = os.environ.get("ULTRON_KNOWLEDGE_ISSUE_NUMBER")
        if not configured_issue:
            return {"status": "DISABLED", "records": []}
        try:
            knowledge_issue = int(configured_issue)
            records = KnowledgeStore(self.queue).read(knowledge_issue)[:5]
            return {"status": "READ", "records": records}
        except (ValueError, TypeError, GitHubAPIError) as exc:
            return {
                "status": "FAILED",
                "records": [],
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            }

    def _write_shared_handover(
        self, source_issue: int, operation: str, status: str, run_id: str
    ) -> dict[str, Any]:
        configured_issue = os.environ.get("ULTRON_KNOWLEDGE_ISSUE_NUMBER")
        if not configured_issue:
            return {"status": "DISABLED"}
        try:
            knowledge_issue = int(configured_issue)
            record = KnowledgeStore(self.queue).append(
                knowledge_issue,
                self.agent,
                "handover",
                {
                    "source_issue": source_issue,
                    "operation": operation,
                    "status": status,
                    "run_id": run_id,
                },
            )
            return {"status": "WRITTEN", "record_id": record["record_id"]}
        except (ValueError, TypeError, GitHubAPIError) as exc:
            return {
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            }

    def _recover_stale_leases(self) -> None:
        for issue in self.queue.list_issues(self.agent, "running"):
            comments = self.queue.comments(issue["number"])
            leases = [(c, _marker(c, "<!-- ULTRON_LEASE ")) for c in comments]
            leases = [(c, data) for c, data in leases if data]
            if not leases:
                continue
            leases.sort(key=lambda item: item[0].get("created_at", ""))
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
            result = execute_task(self.agent, operation, task_input)
            command_evidence = {
                "commands": list(command.commands),
                "command_groups": list(command.command_groups),
                "mode": command.mode,
                "conflict_resolutions": list(command.conflict_resolutions),
                "conflict_directives": list(command.conflict_directives),
            }
            shared_context = self._read_shared_context()
            evidence = {
                "agent": self.agent, "issue": number, "run_id": run_id, "attempt": attempt,
                "command": command_evidence,
                "operation": result.operation, "status": result.status, "output": result.output,
                "shared_context_status": shared_context["status"],
                "shared_context": shared_context["records"],
                "completed_at": utc_now().isoformat(),
            }
            encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":"))
            if len(encoded) > 6000:
                raise ValueError("task output exceeds the 6000-character evidence limit")
            self.queue.add_comment(number,
                f"<!-- ULTRON_COMMAND {json.dumps(command_evidence, separators=(',', ':'))} -->\n"
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': result.status})} -->\n"
                f"**ULTRON {self.agent} evidence**\n\n{FENCE}json\n{json.dumps(evidence, ensure_ascii=False, indent=2)}\n{FENCE}")
            shared_handover = self._write_shared_handover(
                number, result.operation, result.status, run_id
            )
            self.queue.set_status(issue, "verified" if result.status == "COMPLETED" else "blocked")
            return {
                "agent": self.agent, "status": result.status, "issue": number, "run_id": run_id,
                "shared_context_status": shared_context["status"],
                "shared_handover": shared_handover,
            }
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


def send_heartbeat(result: dict[str, Any], agent: str, queue: Any) -> bool:
    """Send a Make heartbeat no more than once every six hours."""
    knowledge_issue_raw = os.environ.get("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "").strip()
    if not knowledge_issue_raw or queue is None:
        raise RuntimeError("shared knowledge issue or GitHub queue is not configured")
    knowledge_issue = int(knowledge_issue_raw)
    store = KnowledgeStore(queue)
    now = utc_now()
    recent = store.read(knowledge_issue, kind="heartbeat")
    if recent:
        latest = max(recent, key=lambda record: record.get("created_at", ""))
        try:
            last_sent = datetime.fromisoformat(latest["created_at"])
            if last_sent.tzinfo is None:
                last_sent = last_sent.replace(tzinfo=UTC)
            if now - last_sent < timedelta(hours=6):
                return False
        except (KeyError, TypeError, ValueError):
            pass

    endpoint = os.environ.get("ULTRON_HEARTBEAT_URL", "").strip()
    if not endpoint:
        raise RuntimeError("ULTRON_HEARTBEAT_URL secret is not configured")
    if not endpoint.startswith("https://"):
        raise RuntimeError("ULTRON_HEARTBEAT_URL must use HTTPS")
    run_id = result.get("run_id") or result.get("cycle_id")
    try:
        uuid.UUID(str(run_id))
    except (ValueError, TypeError, AttributeError):
        run_id = str(uuid.uuid4())
    processed = result.get("processed")
    if processed is None:
        processed = sum(item.get("processed", 0) for item in result.get("agents", []))
    payload = {
        "agent": agent.upper(),
        "status": str(result.get("status", "FAILED")),
        "run_id": str(run_id),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
        "observed_at": now.isoformat(),
        "processed": int(processed),
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"heartbeat endpoint returned HTTP {response.status}")
    store.append(
        knowledge_issue,
        "AUTOMATION",
        "heartbeat",
        {
            "source_issue": knowledge_issue,
            "operation": "heartbeat",
            "status": "COMPLETED",
            "run_id": str(run_id),
        },
    )
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--agent")
    mode.add_argument("--controller", action="store_true")
    args = parser.parse_args()
    agent = "CONTROLLER" if args.controller else args.agent.upper()
    queue = None
    try:
        queue = GitHubQueue.from_environment()
        if args.controller:
            from ultron.controller import Controller

            result = Controller(queue).run_cycle()
        else:
            result = AgentWorker(args.agent, queue).run_once()
    except (GitHubAPIError, ValueError, TypeError, PermissionError) as exc:
        result = {"agent": agent, "status": "FAILED", "error": str(exc)[:1000]}
    try:
        heartbeat_sent = send_heartbeat(result, agent, queue)
        result["heartbeat_status"] = "SENT" if heartbeat_sent else "SKIPPED"
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"agent": agent, "status": "HEARTBEAT_FAILED", "error": str(exc)[:500]}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    sys.exit(main())
