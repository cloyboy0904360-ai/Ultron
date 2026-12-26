"""Existing ULTRON worker entry point for the shared ledger and legacy issue queue."""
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

from ultron.agents import AGENT_LABELS, AGENT_OPERATIONS, TaskResult, execute_task
from ultron.ai_adapter import run_analysis
from ultron.commands import parse_command
from ultron.execution import ExecutionLedger, SharedExecutionLayer
from ultron.github_queue import GitHubAPIError, GitHubQueue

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
            raise ValueError("unknown ULTRON core agent")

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

    def run_once(
        self, dry_run: bool = True, issue_number: int | None = None
    ) -> dict[str, Any]:
        if issue_number is not None:
            if issue_number < 1:
                raise ValueError("issue number must be positive")
            issue = self.queue.get_issue(issue_number)
            issue_labels = [
                label.get("name", "")
                for label in issue.get("labels", [])
                if isinstance(label, dict)
            ]
            agent_labels = [name for name in issue_labels if name.startswith("agent:")]
            status_labels = [name for name in issue_labels if name.startswith("status:")]
            if "pull_request" in issue or issue.get("state") != "open":
                return {"agent": self.agent, "status": "BLOCKED", "issue": issue_number, "processed": 0, "reason": "target must be an open issue"}
            if issue.get("author_association") not in {"OWNER", "COLLABORATOR", "MEMBER"}:
                return {"agent": self.agent, "status": "BLOCKED", "issue": issue_number, "processed": 0, "reason": "target author is not trusted"}
            if len(agent_labels) != 1 or agent_labels[0] not in AGENT_LABELS[self.agent]:
                return {"agent": self.agent, "status": "BLOCKED", "issue": issue_number, "processed": 0, "reason": "target must have exactly one matching agent label"}
            if status_labels != ["status:ready"]:
                return {"agent": self.agent, "status": "BLOCKED", "issue": issue_number, "processed": 0, "reason": "target must have exactly one status:ready label"}
            issues = [issue]
        else:
            if not dry_run:
                self._recover_stale_leases()
            issues = self.queue.list_issues(self.agent, "ready")
        if not issues:
            return {"agent": self.agent, "status": "IDLE", "processed": 0}
        issue = issues[0]
        number = issue["number"]
        comments = self.queue.comments(number)
        attempts = sum(1 for c in comments if "<!-- ULTRON_ATTEMPT " in c.get("body", ""))
        attempt = attempts + 1
        if not dry_run and attempt > MAX_ATTEMPTS:
            self.queue.set_status(issue, "failed")
            self.queue.add_comment(number, "ULTRON failed: maximum manual attempts exceeded.")
            return {"agent": self.agent, "status": "FAILED", "issue": number, "processed": 0}

        run_id = str(uuid.uuid4())
        try:
            command = parse_command(issue.get("body", ""))
            operation, task_input = parse_task(command.task)
            if dry_run:
                if operation == "ai_analysis":
                    required_fields = {"profile_id", "prompt"}
                    allowed_fields = required_fields | {"skill_id"}
                    if not required_fields.issubset(task_input) or not set(task_input).issubset(
                        allowed_fields
                    ):
                        raise ValueError(
                            "ai_analysis input must contain profile_id and prompt, with optional skill_id"
                        )
                elif operation not in AGENT_OPERATIONS[self.agent]:
                    raise PermissionError(
                        f"{self.agent} is not permitted to execute {operation}"
                    )
                if operation == "operational_controls_dry_run":
                    dry_result = execute_task(self.agent, operation, task_input)
                    return {
                        "agent": self.agent,
                        "status": "DRY_RUN",
                        "issue": number,
                        "operation": operation,
                        "controls": dry_result.output,
                        "queue_mutations": 0,
                    }
                return {
                    "agent": self.agent,
                    "status": "DRY_RUN",
                    "issue": number,
                    "operation": operation,
                    "queue_mutations": 0,
                }

            lease = {
                "agent": self.agent, "run_id": run_id, "attempt": attempt,
                "issued_at": utc_now().isoformat(),
            }
            self.queue.set_status(issue, "running")
            self.queue.add_comment(
                number,
                f"<!-- ULTRON_ATTEMPT {attempt} -->\n"
                f"<!-- ULTRON_LEASE {json.dumps(lease, separators=(',', ':'))} -->\n"
                f"ULTRON {self.agent} acquired this task. Run: {run_id}.",
            )
            if operation == "ai_analysis":
                required_fields = {"profile_id", "prompt"}
                allowed_fields = required_fields | {"skill_id"}
                if not required_fields.issubset(task_input) or not set(task_input).issubset(
                    allowed_fields
                ):
                    raise ValueError(
                        "ai_analysis input must contain profile_id and prompt, with optional skill_id"
                    )
                skill_id = task_input.get("skill_id")
                if "skill_id" in task_input and (
                    not isinstance(skill_id, str) or not skill_id.strip()
                ):
                    raise ValueError("skill_id must be a non-empty string")
                ai_enabled = os.environ.get("ULTRON_AI_ENABLED", "").lower() == "true"
                provider_ready = bool(os.environ.get("OPENROUTER_API_KEY", "").strip()) and bool(
                    os.environ.get("ULTRON_OPENROUTER_FREE_MODELS", "").strip()
                )
                if not ai_enabled or not provider_ready:
                    result = TaskResult(
                        operation=operation,
                        status="BLOCKED",
                        output={
                            "reason": "AI is disabled or free-provider configuration is incomplete; no provider request was made.",
                            "external_actions_performed": False,
                        },
                    )
                else:
                    analysis = run_analysis(
                        self.agent,
                        task_input["profile_id"],
                        task_input["prompt"],
                        **({"skill_id": skill_id} if skill_id is not None else {}),
                    )
                    result = TaskResult(
                        operation=operation,
                        status="NOT_VERIFIED",
                        output=analysis,
                    )
            else:
                result = execute_task(self.agent, operation, task_input)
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
            encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":"))
            if len(encoded) > 6000:
                raise ValueError("task output exceeds the 6000-character evidence limit")
            self.queue.add_comment(number,
                f"<!-- ULTRON_COMMAND {json.dumps(command_evidence, separators=(',', ':'))} -->\n"
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': result.status})} -->\n"
                f"**ULTRON {self.agent} evidence**\n\n{FENCE}json\n{json.dumps(evidence, ensure_ascii=False, indent=2)}\n{FENCE}")
            self.queue.set_status(issue, "verified" if result.status == "COMPLETED" else "blocked")
            return {"agent": self.agent, "status": result.status, "issue": number, "run_id": run_id}
        except (ValueError, TypeError, PermissionError, RuntimeError, GitHubAPIError) as exc:
            if dry_run:
                return {
                    "agent": self.agent,
                    "status": "FAILED",
                    "issue": number,
                    "error": str(exc)[:1000],
                    "queue_mutations": 0,
                }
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


def run_ledger_once(
    agent: str,
    database: str,
    *,
    execute: bool = False,
    provider: Any = None,
) -> dict[str, Any]:
    """Run one task from the shared ledger using one of the four existing workers."""
    ledger = ExecutionLedger(database)
    layer = SharedExecutionLayer(ledger)
    task = ledger.next_ready_task(agent)
    if task is None:
        return {"agent": agent.upper(), "status": "IDLE", "processed": 0}
    if not execute:
        return {
            "agent": agent.upper(), "status": "DRY_RUN", "processed": 0,
            "task_id": task.task_id, "department_id": task.department_id,
        }
    result = layer.run_next(agent, provider=provider)
    if result is None:
        return {"agent": agent.upper(), "status": "IDLE", "processed": 0}
    return {
        "agent": agent.upper(), "status": result.status, "processed": 1,
        "task_id": result.task_id, "department_id": result.department_id,
    }


def send_heartbeat(result: dict[str, Any], agent: str) -> dict[str, str]:
    """Report a run only when the Make webhook has been explicitly enabled."""
    if str(result.get("status", "")).upper() == "DRY_RUN":
        return {"status": "SKIPPED_DRY_RUN"}
    if os.environ.get("ULTRON_HEARTBEAT_ENABLED", "").lower() != "true":
        return {"status": "SKIPPED_DISABLED"}
    endpoint = os.environ.get("ULTRON_HEARTBEAT_URL", "").strip()
    if not endpoint:
        raise RuntimeError("ULTRON_HEARTBEAT_URL secret is not configured")
    if not endpoint.startswith("https://hook.eu1.make.com/"):
        raise ValueError("ULTRON_HEARTBEAT_URL must be an HTTPS Make webhook URL")
    payload = {
        "agent": agent.upper(),
        "status": str(result.get("status", "FAILED")),
        "run_id": str(result.get("run_id", os.environ.get("GITHUB_RUN_ID", "unknown"))),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
        "observed_at": utc_now().isoformat(),
        "processed": int(result.get("processed", 1 if result.get("issue") else 0)),
    }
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
                return {"status": "SENT"}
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
    parser.add_argument("--agent")
    parser.add_argument("--issue-number", type=int, help="target one exact ready issue")
    parser.add_argument(
        "--execute", action="store_true",
        help="perform queue updates and task execution; default is non-mutating dry-run",
    )
    parser.add_argument(
        "--controls-dry-run", action="store_true",
        help="exercise finance and publishing controls with synthetic data only; no network or writes",
    )
    parser.add_argument(
        "--ledger-db", help="use the shared execution ledger on a persistent private host volume"
    )
    parser.add_argument(
        "--continuous", action="store_true",
        help="poll the shared ledger continuously; requires --ledger-db and --execute",
    )
    parser.add_argument("--poll-seconds", type=int, default=5)
    args = parser.parse_args()
    if args.controls_dry_run:
        dry_result = execute_task("FINANCE_CONTROL", "operational_controls_dry_run", {})
        print(json.dumps({
            "agent": "FINANCE_CONTROL",
            "status": "DRY_RUN",
            **dry_result.output,
        }, ensure_ascii=False))
        return 0 if dry_result.status == "COMPLETED" else 1
    if not args.agent:
        parser.error("--agent is required unless --controls-dry-run is used")
    if args.issue_number is not None and args.issue_number < 1:
        parser.error("--issue-number must be a positive integer")
    if args.continuous and not args.ledger_db:
        parser.error("--continuous requires --ledger-db")
    if args.ledger_db:
        if args.issue_number is not None:
            parser.error("--issue-number cannot be combined with --ledger-db")
        if args.continuous and not args.execute:
            parser.error("--continuous requires --execute")
        if not 1 <= args.poll_seconds <= 60:
            parser.error("--poll-seconds must be between 1 and 60")
        while True:
            try:
                result = run_ledger_once(
                    args.agent, args.ledger_db, execute=args.execute
                )
                print(json.dumps(result, ensure_ascii=False), flush=True)
                if not args.continuous:
                    return 0 if result["status"] != "FAILED" else 1
                if result["status"] == "IDLE":
                    time.sleep(args.poll_seconds)
            except (OSError, RuntimeError, ValueError, TypeError, PermissionError) as exc:
                result = {
                    "agent": args.agent.upper(), "status": "BLOCKED",
                    "error_type": type(exc).__name__, "error": str(exc)[:500],
                }
                print(json.dumps(result, ensure_ascii=False), file=sys.stderr, flush=True)
                if not args.continuous:
                    return 1
                time.sleep(args.poll_seconds)
    try:
        result = AgentWorker(args.agent, GitHubQueue.from_environment()).run_once(
            dry_run=not args.execute, issue_number=args.issue_number
        )
    except (GitHubAPIError, ValueError, TypeError, PermissionError) as exc:
        result = {"agent": args.agent.upper(), "status": "FAILED", "error": str(exc)[:1000]}
    try:
        heartbeat = send_heartbeat(result, args.agent)
        result["heartbeat"] = heartbeat["status"]
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"agent": args.agent.upper(), "status": "HEARTBEAT_FAILED", "error": str(exc)[:500]}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] != "FAILED" else 1


if __name__ == "__main__":
    sys.exit(main())
