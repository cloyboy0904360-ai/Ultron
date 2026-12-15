import json

import pytest

from ultron.agents import SPECIALIST_OPERATIONS, SPECIALIST_REGISTRY, SPECIALIST_TO_CORE
from ultron.worker import AgentWorker

FENCE = chr(96) * 3

SMOKE_TASKS = {
    "nova": ("break_down_objective", {
        "objective": "Assess a fictional zero-upfront earning route",
        "constraints": ["No fees", "No external submission"],
    }),
    "forge": ("code_review_checklist", {
        "objective": "Review a synthetic sample script",
        "files": ["sample.py"],
    }),
    "sales": ("draft_reply", {
        "lead_context": "This is a fictional enquiry",
        "offer": "A sample service",
        "next_step": "Review the draft before sending",
    }),
    "ops": ("fulfilment_readiness", {
        "payment_verified": True,
        "supplier_stock_verified": True,
        "delivery_method_verified": True,
        "customer_address_present": True,
    }),
    "finance": ("calculate_margin", {
        "revenue_pence": 1000,
        "cost_pence": 400,
        "fees_pence": 50,
    }),
    "pixel": ("draft_product_listing", {
        "product_name": "Synthetic Sample Product",
        "features": ["Test feature"],
        "condition": "New sample",
        "delivery": "No delivery; test only",
    }),
}


class SpecialistQueue:
    def __init__(self, specialist_id, operation, task_input):
        self.specialist_id = specialist_id
        self.issue_status = "ready"
        self.issue = {
            "number": 700 + list(SMOKE_TASKS).index(specialist_id),
            "body": FENCE + "ultron-task\n" + json.dumps({
                "operation": operation, "input": task_input
            }) + "\n" + FENCE,
            "labels": [
                {"name": f"agent:{specialist_id}"},
                {"name": "status:ready"},
            ],
        }
        self._comments = []

    def list_issues(self, agent, status):
        if agent == self.specialist_id and status == self.issue_status:
            return [self.issue]
        return []

    def comments(self, issue_number):
        return list(self._comments)

    def add_comment(self, issue_number, body):
        self._comments.append({"body": body, "created_at": "2026-12-15T00:00:00+00:00"})

    def set_status(self, issue, status):
        self.issue_status = status


def test_six_specialists_have_distinct_queue_identities():
    expected = {"nova", "forge", "sales", "ops", "finance", "pixel"}
    assert set(SPECIALIST_REGISTRY) == expected
    assert set(SPECIALIST_OPERATIONS) == expected
    assert set(SPECIALIST_TO_CORE) == expected
    assert {SPECIALIST_REGISTRY[key]["label"] for key in expected} == {
        f"agent:{key}" for key in expected
    }


@pytest.mark.parametrize("specialist_id", list(SMOKE_TASKS))
def test_each_specialist_runs_its_own_synthetic_task(specialist_id):
    operation, task_input = SMOKE_TASKS[specialist_id]
    queue = SpecialistQueue(specialist_id, operation, task_input)

    result = AgentWorker(specialist_id, queue).run_once()

    assert result["status"] == "COMPLETED"
    assert result["specialist_id"] == specialist_id
    assert queue.issue_status == "verified"
    result_comment = next(
        item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"]
    )
    assert f'"specialist_id": "{specialist_id}"' in result_comment
    assert '"external_actions_performed": false' in result_comment


def test_specialist_cannot_run_another_roles_operation():
    queue = SpecialistQueue(
        "nova",
        "calculate_margin",
        {"revenue_pence": 1000, "cost_pence": 200, "fees_pence": 50},
    )

    result = AgentWorker("nova", queue).run_once()

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"

@pytest.mark.parametrize("specialist_id", list(SPECIALIST_REGISTRY))
def test_specialist_registry_matches_permission_boundary(specialist_id):
    core_agent = SPECIALIST_TO_CORE[specialist_id]
    assert SPECIALIST_REGISTRY[specialist_id]["core_agent"] == core_agent
    assert SPECIALIST_OPERATIONS[specialist_id] <= __import__(
        "ultron.agents", fromlist=["AGENT_OPERATIONS"]
    ).AGENT_OPERATIONS[core_agent]
