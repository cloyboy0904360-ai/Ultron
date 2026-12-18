"""One-shot GitHub Actions worker for one of ULTRON's four core agents."""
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

from ultron.agents import AGENT_OPERATIONS, TaskResult
from ultron.ai_adapter import TransientAIError, run_analysis
from ultron.commands import parse_command
from ultron.delegation import build_delegation_plan
from ultron.evidence import encode_evidence
from ultron.github_queue import GitHubAPIError, GitHubQueue
from ultron.permissions import decide_tool_permission
from ultron.tool_executor import ToolExecutor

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


def _safe_failure_record(agent: str, issue: int, run_id: str, attempt: int, exc: Exception) -> dict[str, Any]:
    """Keep useful failure evidence while withholding secrets and direct contact data."""
    failure = {
        "evidence_schema_version": 1,
        "evidence_capture_status": "FAILURE_CAPTURED",
        "external_actions_performed": False,
        "agent": agent,
        "issue": issue,
        "run_id": run_id,
        "attempt": attempt,
        "status": "FAILED",
        "error_type": type(exc).__name__,
        "error": str(exc)[:1000],
        "failed_at": utc_now().isoformat(),
    }
    try:
        encode_evidence(failure)
    except (ValueError, TypeError):
        failure["error"] = "Failure detail withheld by the evidence privacy check."
        encode_evidence(failure)
    return failure


def _handoff_failure_diagnosis(
    queue: GitHubQueue, agent: str, issue: int, failed_operation: str,
    failure: dict[str, Any],
) -> dict[str, Any]:
    """Create one idempotent, privacy-safe diagnostic task for the OPERATIONS worker."""
    create_child = getattr(queue, "create_delegated_task", None)
    if not callable(create_child):
        return {"status": "HANDOFF_UNAVAILABLE", "reason": "queue does not support delegated tasks"}
    payload = {
        "failed_agent": agent,
        "failed_operation": failed_operation or "unknown",
        "error_type": str(failure.get("error_type", "UnknownError")),
        "error_summary": str(failure.get("error", "Failure detail withheld"))[:500],
        "attempt": str(failure.get("attempt", 1)),
        "run_id": str(failure.get("run_id", "unknown")),
        "affected_component": "worker task execution",
    }
    try:
        plan = build_delegation_plan(agent, [{"operation": "diagnose_failure", "input": payload}])
        child = create_child(issue, plan[0])
        return {
            "status": "DIAGNOSTIC_TASK_CREATED",
            "issue": child.get("number"),
            "url": child.get("html_url"),
            "agent": plan[0].target_agent,
        }
    except (ValueError, TypeError, PermissionError, RuntimeError, OSError, KeyError, AttributeError) as exc:
        return {"status": "HANDOFF_FAILED", "reason": type(exc).__name__}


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

        operation = "unknown"
        try:
            command = parse_command(issue.get("body", ""))
            operation, task_input = parse_task(command.task)
            if operation == "delegate_tasks":
                permission = decide_tool_permission(self.agent, "delegate_task")
                if not permission.allowed:
                    raise PermissionError(permission.reason)
                if set(task_input) != {"tasks"}:
                    raise ValueError("delegate_tasks input must contain exactly tasks")
                plan = build_delegation_plan(self.agent, task_input["tasks"])
                delegated = []
                for delegated_task in plan:
                    child = self.queue.create_delegated_task(number, delegated_task)
                    delegated.append({
                        "issue": child.get("number"),
                        "url": child.get("html_url"),
                        "agent": delegated_task.target_agent,
                        "operation": delegated_task.operation,
                    })
                result = TaskResult(
                    operation=operation,
                    status="COMPLETED",
                    output={
                        "delegated_tasks": delegated,
                        "child_tasks_created": len(delegated),
                        "delegation_only": True,
                    },
                )
            elif operation == "ai_analysis":
                permission = decide_tool_permission(self.agent, "research")
                if not permission.allowed:
                    raise PermissionError(permission.reason)
                if set(task_input) != {"profile_id", "prompt"}:
                    raise ValueError("ai_analysis input must contain exactly profile_id and prompt")
                result = TaskResult(
                    operation=operation,
                    status="NOT_VERIFIED",
                    output=run_analysis(self.agent, task_input["profile_id"], task_input["prompt"]),
                )
            else:
                result = ToolExecutor().execute(self.agent, operation, task_input)
            command_evidence = {
                "commands": list(command.commands),
                "command_groups": list(command.command_groups),
                "mode": command.mode,
                "conflict_resolutions": list(command.conflict_resolutions),
                "conflict_directives": list(command.conflict_directives),
            }
            evidence = {
                "evidence_schema_version": 1,
                "evidence_capture_status": "CAPTURED",
                "external_actions_performed": False,
                "independent_source_verification": "NOT_PERFORMED",
                "agent": self.agent, "issue": number, "run_id": run_id, "attempt": attempt,
                "command": command_evidence,
                "operation": result.operation, "status": result.status, "output": result.output,
                "completed_at": utc_now().isoformat(),
            }
            encode_evidence(evidence)
            self.queue.add_comment(number,
                f"<!-- ULTRON_COMMAND {json.dumps(command_evidence, separators=(',', ':'))} -->\n"
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': result.status})} -->\n"
                f"**ULTRON {self.agent} evidence**\n\n{FENCE}json\n{json.dumps(evidence, ensure_ascii=False, indent=2)}\n{FENCE}")
            self.queue.set_status(issue, "verified" if result.status == "COMPLETED" else "blocked")
            return {"agent": self.agent, "status": result.status, "issue": number, "run_id": run_id}
        except TransientAIError as exc:
            if attempt < MAX_ATTEMPTS:
                retry = {
                    "agent": self.agent, "issue": number, "run_id": run_id,
                    "attempt": attempt, "status": "RETRY_SCHEDULED",
                    "error_type": type(exc).__name__, "error": str(exc)[:500],
                    "retry_after": "next scheduled worker run",
                }
                self.queue.add_comment(number,
                    f"<!-- ULTRON_RETRY {json.dumps(retry, separators=(',', ':'))} -->\n"
                    f"**ULTRON {self.agent} retry scheduled**\n\n"
                    f"Transient provider failure on attempt {attempt}/{MAX_ATTEMPTS}. "
                    "The task has been returned to READY for the next worker run.")
                self.queue.set_status(issue, "ready")
                return {
                    "agent": self.agent, "status": "RETRY_SCHEDULED",
                    "issue": number, "run_id": run_id, "attempt": attempt,
                }
            failure = _safe_failure_record(self.agent, number, run_id, attempt, exc)
            handoff = _handoff_failure_diagnosis(self.queue, self.agent, number, operation, failure)
            failure["diagnostic_handoff"] = handoff
            self.queue.add_comment(number,
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': 'FAILED'})} -->\n"
                f"**ULTRON {self.agent} failure report**\n\n{FENCE}json\n{json.dumps(failure, indent=2)}\n{FENCE}")
            self.queue.set_status(issue, "failed")
            return {"agent": self.agent, "status": "FAILED", "issue": number, "run_id": run_id,
                    "diagnostic_handoff": handoff.get("status")}
        except (ValueError, TypeError, PermissionError, RuntimeError, GitHubAPIError, OSError, KeyError, AttributeError) as exc:
            failure = _safe_failure_record(self.agent, number, run_id, attempt, exc)
            handoff = _handoff_failure_diagnosis(self.queue, self.agent, number, operation, failure)
            failure["diagnostic_handoff"] = handoff
            self.queue.add_comment(number,
                f"<!-- ULTRON_RESULT {json.dumps({'run_id': run_id, 'status': 'FAILED'})} -->\n"
                f"**ULTRON {self.agent} failure report**\n\n{FENCE}json\n{json.dumps(failure, indent=2)}\n{FENCE}")
            self.queue.set_status(issue, "failed")
            return {"agent": self.agent, "status": "FAILED", "issue": number, "run_id": run_id,
                    "diagnostic_handoff": handoff.get("status")}


def send_heartbeat(result: dict[str, Any], agent: str) -> None:
    """Report one core-agent run to the central Make webhook."""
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
    except (GitHubAPIError, ValueError, TypeError, PermissionError) as exc:
        result = {"agent": args.agent.upper(), "status": "FAILED", "error": str(exc)[:1000]}
    try:
        send_heartbeat(result, args.agent)
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"agent": args.agent.upper(), "status": "HEARTBEAT_FAILED", "error": str(exc)[:500]}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] != "FAILED" else 1


if __name__ == "__main__":
    sys.exit(main())
