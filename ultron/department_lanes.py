"""Independent Marketing, Research and Development queues for every specialist profile.

GitHub Issues provide durable queue records; each profile/department pair has a
separate label namespace and bounded worker invocation. The worker reuses the
existing safe core handler and cannot expand its operation permissions.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ultron.agents import AGENT_OPERATIONS
from ultron.ai_adapter import ALLOWED_PROFILES_BY_AGENT
from ultron.github_queue import GitHubQueue
from ultron.worker import AgentWorker, parse_task

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "config" / "agents" / "profiles.json"
DEPARTMENTS = ("marketing", "research", "development")

DEPARTMENT_OPERATIONS = {
    "marketing": frozenset({
        "department_work", "draft_reply", "draft_growth_experiment",
        "draft_customer_response", "draft_product_listing", "keyword_brief",
    }),
    "research": frozenset({
        "department_work", "break_down_objective", "keyword_brief",
        "supplier_evidence_check", "product_quality_check",
        "calculate_unit_economics", "calculate_margin", "summarise_kpis",
        "screen_employment_opportunity",
    }),
    "development": frozenset({
        "department_work", "code_review_checklist", "prioritise_tasks",
        "workflow_readiness_check", "security_gate",
        "operational_controls_dry_run",
    }),
}


@dataclass(frozen=True)
class DepartmentLane:
    profile_id: str
    core_worker: str
    department: str

    @property
    def queue_key(self) -> str:
        return f"{self.profile_id}:{self.department}"

    @property
    def labels(self) -> tuple[str, str]:
        return (f"agent:{self.profile_id}", f"department:{self.department}")

    @property
    def allowed_operations(self) -> frozenset[str]:
        return DEPARTMENT_OPERATIONS[self.department] & AGENT_OPERATIONS[self.core_worker]


def build_lanes(departments: tuple[str, ...] = DEPARTMENTS) -> tuple[DepartmentLane, ...]:
    """Build one independent lane for every registered profile and department."""
    if not isinstance(departments, tuple) or any(item not in DEPARTMENTS for item in departments):
        raise ValueError("unknown department")
    if len(set(departments)) != len(departments):
        raise ValueError("departments must be unique")
    try:
        registry = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("specialist profile registry is unavailable or invalid") from None
    profiles = registry.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise ValueError("specialist profile registry must contain profiles")

    profile_to_core = {
        profile_id: core
        for core, profile_ids in ALLOWED_PROFILES_BY_AGENT.items()
        for profile_id in profile_ids
    }
    lanes: list[DepartmentLane] = []
    seen: set[str] = set()
    for profile in profiles:
        if not isinstance(profile, dict):
            raise TypeError("each specialist profile must be an object")
        profile_id = profile.get("id")
        if not isinstance(profile_id, str) or not profile_id or profile_id in seen:
            raise ValueError("specialist profile ids must be unique non-empty strings")
        seen.add(profile_id)
        core = profile_to_core.get(profile_id)
        if core is None:
            raise ValueError(f"specialist profile {profile_id!r} has no runtime owner")
        for department in departments:
            lane = DepartmentLane(profile_id, core, department)
            lanes.append(lane)
    return tuple(lanes)


def validate_lane_labels(
    labels: list[str], profile_id: str, department: str
) -> bool:
    """Require one exact profile label and one exact department label."""
    if department not in DEPARTMENTS:
        return False
    profile_labels = [item for item in labels if item.startswith("agent:")]
    department_labels = [item for item in labels if item.startswith("department:")]
    return (
        profile_labels == [f"agent:{profile_id}"]
        and department_labels == [f"department:{department}"]
    )


class _DepartmentQueueView:
    """Expose one department queue through the core worker's queue interface."""

    def __init__(self, queue: GitHubQueue, lane: DepartmentLane):
        self.queue = queue
        self.lane = lane

    def list_issues(self, agent: str, status: str) -> list[dict[str, Any]]:
        if agent.upper() != self.lane.core_worker:
            return []
        return self.queue.list_department_issues(
            self.lane.profile_id, self.lane.department, status
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self.queue, name)


class DepartmentWorker:
    """Seed and execute one task from exactly one profile/department queue."""

    def __init__(self, lane: DepartmentLane, queue: GitHubQueue):
        self.lane = lane
        self.queue = queue
        self.lane_queue = _DepartmentQueueView(queue, lane)
        self.worker = AgentWorker(lane.core_worker, self.lane_queue)

    def _seed_if_idle(self) -> None:
        labels = [
            *self.lane.labels,
            "status:ready", "status:running", "status:blocked",
            "status:verified", "status:failed",
        ]
        self.queue.ensure_labels(labels)
        for status in ("ready", "running", "blocked", "failed"):
            if self.queue.list_department_issues(
                self.lane.profile_id, self.lane.department, status
            ):
                return

        task = {
            "operation": "department_work",
            "input": {
                "department": self.lane.department,
                "objective": (
                    "Advance AIRWISE UK promotion of the Shark NeverChange5 Air Purifier "
                    "using the canonical TikTok Shop product destination."
                ),
                "context": [
                    "Brand: AIRWISE UK; keep public identity anonymous.",
                    "Product: Shark NeverChange5 Air Purifier.",
                    (
                        "Canonical affiliate destination: "
                        "https://www.tiktok.com/view/product/1729468961013927739"
                    ),
                    "Owner-supplied commission is £4 per sale; verify current terms.",
                    "Owner-supplied displayed price was £89.99; recheck live listing before use.",
                ],
                "constraints": [
                    "£0 spend; no paid services, APIs, credits or subscriptions.",
                    "Draft and internal work only unless existing channel authority is verified.",
                    "No new accounts, connections, Shopify, spam or duplicate mass-posting.",
                    "Use only verified product claims and clear affiliate disclosure.",
                ],
            },
        }
        fence = chr(96) * 3
        body = (
            f"<!-- ULTRON_DEPARTMENT_TASK profile={self.lane.profile_id} "
            f"department={self.lane.department} -->\n\n"
            "Automatically seeded AIRWISE UK department work item.\n\n"
            f"{fence}ultron-task\n"
            + json.dumps(task, ensure_ascii=False)
            + f"\n{fence}"
        )
        self.queue.create_department_issue(
            self.lane.profile_id,
            self.lane.department,
            f"AIRWISE UK — {self.lane.profile_id.upper()} / {self.lane.department.title()}",
            body,
        )

    def run_once(self, dry_run: bool = True) -> dict[str, Any]:
        self.worker._recover_stale_leases()
        self._seed_if_idle()
        for issue in self.queue.list_department_issues(
            self.lane.profile_id, self.lane.department, "ready"
        ):
            labels = [
                item.get("name", "")
                for item in issue.get("labels", [])
                if isinstance(item, dict)
            ]
            if not validate_lane_labels(labels, self.lane.profile_id, self.lane.department):
                continue
            operation, _ = parse_task(issue.get("body", ""))
            if operation not in self.lane.allowed_operations:
                continue
            result = self.worker.run_once(
                dry_run=dry_run, issue_number=issue["number"]
            )
            return {
                **result,
                "profile": self.lane.profile_id,
                "department": self.lane.department,
                "queue": self.lane.queue_key,
            }
        return {
            "profile": self.lane.profile_id,
            "department": self.lane.department,
            "queue": self.lane.queue_key,
            "status": "IDLE",
            "processed": 0,
        }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile")
    parser.add_argument("--department", choices=DEPARTMENTS)
    parser.add_argument("--all", action="store_true", help="run all registered department queues")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.all and (args.profile or args.department):
        parser.error("--all cannot be combined with --profile or --department")
    if not args.all and (not args.profile or not args.department):
        parser.error("provide --all or both --profile and --department")

    queue = GitHubQueue.from_environment()
    try:
        if args.all:
            results = []
            for lane in build_lanes():
                try:
                    result = DepartmentWorker(lane, queue).run_once(
                        dry_run=not args.execute
                    )
                except (ValueError, TypeError, PermissionError, RuntimeError) as exc:
                    result = {
                        "profile": lane.profile_id,
                        "department": lane.department,
                        "queue": lane.queue_key,
                        "status": "FAILED",
                        "error": str(exc)[:1000],
                    }
                results.append(result)
            print(json.dumps(results, ensure_ascii=False))
            return 0 if all(item.get("status") != "FAILED" for item in results) else 1

        lanes = {lane.queue_key: lane for lane in build_lanes()}
        key = f"{args.profile}:{args.department}"
        if key not in lanes:
            parser.error("unknown specialist profile or department lane")
        result = DepartmentWorker(lanes[key], queue).run_once(dry_run=not args.execute)
    except (ValueError, TypeError, PermissionError, RuntimeError) as exc:
        result = {
            "profile": args.profile,
            "department": args.department,
            "status": "FAILED",
            "error": str(exc)[:1000],
        }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("status") != "FAILED" else 1

if __name__ == "__main__":
    sys.exit(main())
