"""One-shot GitHub Actions worker entry point for one ULTRON agent."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from datetime import UTC, datetime, timedelta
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
            records = KnowledgeStore(self.queue).read(knowledge_issue)[-5:]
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
                "shared_handover": {
                    "status": "FAILED",
                    "error_type": "X" * 50,
                    "error": "x" * 500,
                },
                "completed_at": utc_now().isoformat(),
            }
            encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":"))
            if len(encoded) > 6000:
                raise ValueError("task output exceeds the 6000-character evidence limit")
            shared_handover = self._write_shared_handover(
                number, result.operation, result.status, run_id
            )
            evidence["shared_handover"] = shared_handover
            self.queue.add_comment(number,
                f"<!-- ULTRON_COMMAND {json.dumps(command_evidence, separators=(',', ':'))} -->\n"
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': result.status})} -->\n"
                f"**ULTRON {self.agent} evidence**\n\n{FENCE}json\n{json.dumps(evidence, ensure_ascii=False, indent=2)}\n{FENCE}")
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


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--agent")
    mode.add_argument("--controller", action="store_true")
    args = parser.parse_args()
    try:
        queue = GitHubQueue.from_environment()
        if args.controller:
            from ultron.controller import Controller

            result = Controller(queue).run_cycle()
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["status"] == "COMPLETED" else 1
        result = AgentWorker(args.agent, queue).run_once()
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] != "FAILED" else 1
    except (GitHubAPIError, ValueError, TypeError, PermissionError) as exc:
        print(json.dumps({
            "agent": args.agent.upper() if args.agent else None,
            "status": "FAILED",
            "error": str(exc)[:1000],
        }))
        return 1


if __name__ == "__main__":
    sys.exit(main())
