import json
from datetime import UTC, datetime, timedelta

import pytest

import ultron.worker as worker_module
from ultron.agents import AGENT_OPERATIONS
from ultron.worker import AgentWorker, parse_task
from ultron.knowledge import KnowledgeStore

FENCE = chr(96) * 3


class FakeQueue:
    def __init__(self, issue=None, comments=None):
        self.issue = issue or {
            "number": 42,
            "body": FENCE + "ultron-task\n" + '{"operation":"calculate_margin","input":{"revenue_pence":900,"cost_pence":300,"fees_pence":50}}' + "\n" + FENCE,
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        }
        self.issue_status = "ready"
        self._comments = comments or []

    def list_issues(self, agent, status):
        return [self.issue] if agent == "FINANCE" and status == self.issue_status else []

    def comments(self, issue_number):
        return list(self._comments)

    def add_comment(self, issue_number, body):
        self._comments.append({
            "body": body,
            "created_at": datetime.now(tz=UTC).isoformat(),
            "user": {"login": "github-actions[bot]"},
            "author_association": "NONE",
        })

    def set_status(self, issue, status):
        self.issue_status = status


def test_parse_task_accepts_structured_json():
    operation, data = parse_task(FENCE + "ultron-task\n" + '{"operation":"x","input":{"a":1}}' + "\n" + FENCE)
    assert operation == "x"
    assert data == {"a": 1}


def test_parse_task_rejects_extra_fields():
    with pytest.raises(ValueError, match="exactly operation and input"):
        parse_task(FENCE + "ultron-task\n" + '{"operation":"x","input":{},"unsafe":true}' + "\n" + FENCE)


def test_worker_parses_command_prefix_and_records_command_evidence():
    queue = FakeQueue()
    task_block = queue.issue["body"]
    queue.issue["body"] = "/code\nReview the calculation implementation.\n\n" + task_block

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "COMPLETED"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"commands":["code"]' in evidence
    assert '"mode":"command"' in evidence
    assert '"gross_profit_pence": 550' in evidence


def test_worker_rejects_unknown_command_prefix_before_execution():
    queue = FakeQueue()
    queue.issue["body"] = "/not-a-command\n" + queue.issue["body"]

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "unknown command: /not-a-command" in failure


def test_worker_records_evidence_and_marks_verified():
    queue = FakeQueue()
    result = AgentWorker("FINANCE", queue).run_once()
    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any("ULTRON_RESULT" in item["body"] and "gross_profit_pence" in item["body"] for item in queue._comments)


def test_worker_rejects_cross_agent_operation_and_reports_failure():
    queue = FakeQueue()
    queue.issue["body"] = FENCE + "ultron-task\n" + '{"operation":"draft_reply","input":{"lead_context":"x","offer":"y","next_step":"z"}}' + "\n" + FENCE
    result = AgentWorker("FINANCE", queue).run_once()
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    assert any("failure report" in item["body"] for item in queue._comments)


def test_worker_is_idle_when_no_task_is_ready():
    queue = FakeQueue()
    queue.issue_status = "running"
    result = AgentWorker("FINANCE", queue).run_once()
    assert result == {"agent": "FINANCE", "status": "IDLE", "processed": 0}


def test_worker_reclaims_stale_lease():
    old = (datetime.now(tz=UTC) - timedelta(minutes=45)).isoformat()
    queue = FakeQueue()
    queue.issue_status = "running"
    queue._comments.append({
        "body": "<!-- ULTRON_LEASE " + '{"run_id":"old-run"}' + " -->",
        "created_at": old,
    })
    worker = AgentWorker("FINANCE", queue)
    worker._recover_stale_leases()
    assert queue.issue_status == "ready"
    assert any("Expired FINANCE lease reclaimed" in item["body"] for item in queue._comments)


def test_worker_accepts_all_sixteen_registered_agent_names():
    assert len(AGENT_OPERATIONS) == 16
    for agent in AGENT_OPERATIONS:
        worker = AgentWorker(agent, FakeQueue())
        assert worker.agent == agent


def test_worker_publishes_non_sensitive_handover_reference_when_configured(monkeypatch):
    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    queue = FakeQueue()

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "COMPLETED"
    handover = next(
        item["body"] for item in queue._comments
        if "ULTRON_KNOWLEDGE" in item["body"]
    )
    assert '"source_issue":42' in handover
    assert '"operation":"calculate_margin"' in handover
    assert '"run_id":' in handover


def test_worker_does_not_write_shared_handover_when_not_configured(monkeypatch):
    monkeypatch.delenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", raising=False)
    queue = FakeQueue()

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "COMPLETED"
    assert not any("ULTRON_KNOWLEDGE" in item["body"] for item in queue._comments)


def test_worker_reads_recent_shared_handover_context(monkeypatch):
    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    queue = FakeQueue()
    queue._comments.append({
        "body": '<!-- ULTRON_KNOWLEDGE {"schema_version":1,"record_id":"12345678-1234-1234-1234-123456789abc","agent":"NOVA","kind":"handover","created_at":"2026-12-13T00:00:00+00:00","payload":{"source_issue":7,"operation":"break_down_objective","status":"COMPLETED","run_id":"12345678-1234-1234-1234-123456789abc"}} -->',
        "user": {"login": "github-actions[bot]"},
        "author_association": "NONE",
    })

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "COMPLETED"
    evidence = next(
        item["body"] for item in queue._comments
        if "ULTRON_RESULT" in item["body"]
    )
    assert '"shared_context_status": "READ"' in evidence
    assert '"agent": "NOVA"' in evidence
    assert '"source_issue": 7' in evidence


def test_worker_does_not_publish_handover_before_oversized_evidence_is_rejected(monkeypatch):
    class OversizedResult:
        def __init__(self):
            self.operation = "calculate_margin"
            self.status = "COMPLETED"
            self.output = {"large": "x" * 7000}

    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    monkeypatch.setattr(worker_module, "execute_task", lambda *args: OversizedResult())
    queue = FakeQueue()

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "FAILED"
    assert not any("ULTRON_KNOWLEDGE" in item["body"] for item in queue._comments)


def test_worker_does_not_publish_handover_when_task_evidence_cannot_be_saved(monkeypatch):
    from ultron.github_queue import GitHubAPIError

    class FailingEvidenceQueue(FakeQueue):
        def add_comment(self, issue_number, body):
            if "ULTRON_COMMAND" in body:
                raise GitHubAPIError("evidence comment unavailable")
            super().add_comment(issue_number, body)

    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    queue = FailingEvidenceQueue()

    result = AgentWorker("FINANCE", queue).run_once()

    assert result["status"] == "FAILED"
    assert not any("ULTRON_KNOWLEDGE" in item["body"] for item in queue._comments)


def test_worker_uses_newest_lease_when_comments_are_newest_first():
    old = (datetime.now(tz=UTC) - timedelta(minutes=45)).isoformat()
    fresh = (datetime.now(tz=UTC) - timedelta(minutes=2)).isoformat()
    queue = FakeQueue()
    queue.issue_status = "running"
    queue._comments.extend([
        {
            "body": '<!-- ULTRON_LEASE {"run_id":"fresh-run"} -->',
            "created_at": fresh,
        },
        {
            "body": '<!-- ULTRON_LEASE {"run_id":"old-run"} -->',
            "created_at": old,
        },
    ])

    AgentWorker("FINANCE", queue)._recover_stale_leases()

    assert queue.issue_status == "running"


def test_worker_loads_the_five_most_recent_shared_records(monkeypatch):
    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    queue = FakeQueue()
    for index in range(6):
        record_id = f"00000000-0000-0000-0000-{index + 1:012d}"
        record = {
            "schema_version": 1,
            "record_id": record_id,
            "agent": "NOVA",
            "kind": "handover",
            "created_at": "2026-12-13T00:00:00+00:00",
            "payload": {
                "source_issue": 100 - index,
                "operation": "break_down_objective",
                "status": "COMPLETED",
                "run_id": record_id,
            },
        }
        queue._comments.append({
            "body": "<!-- ULTRON_KNOWLEDGE " + json.dumps(record) + " -->",
            "user": {"login": "github-actions[bot]"},
            "author_association": "NONE",
        })

    AgentWorker("FINANCE", queue).run_once()

    evidence = next(
        item["body"] for item in queue._comments
        if "ULTRON_RESULT" in item["body"]
    )
    assert '"source_issue": 100' in evidence
    assert '"source_issue": 96' in evidence
    assert '"source_issue": 95' not in evidence


def test_make_heartbeat_is_skipped_when_recent_record_exists(monkeypatch):
    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://example.com/hook")
    queue = FakeQueue()
    KnowledgeStore(queue).append(
        9001,
        "AUTOMATION",
        "heartbeat",
        {
            "source_issue": 9001,
            "operation": "heartbeat",
            "status": "COMPLETED",
            "run_id": "12345678-1234-1234-1234-123456789abc",
        },
    )

    def unexpected_request(*args, **kwargs):
        raise AssertionError("recent heartbeat must suppress the Make request")

    monkeypatch.setattr(worker_module.urllib.request, "urlopen", unexpected_request)

    sent = worker_module.send_heartbeat(
        {"status": "COMPLETED", "cycle_id": "12345678-1234-1234-1234-123456789def"},
        "CONTROLLER",
        queue,
    )

    assert sent is False


def test_make_heartbeat_sends_and_records_when_due(monkeypatch):
    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    monkeypatch.setenv("ULTRON_KNOWLEDGE_ISSUE_NUMBER", "9001")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://example.com/hook")
    queue = FakeQueue()
    requests = []
    monkeypatch.setattr(
        worker_module.urllib.request,
        "urlopen",
        lambda request, timeout: requests.append((request, timeout)) or Response(),
    )

    sent = worker_module.send_heartbeat(
        {
            "status": "COMPLETED",
            "cycle_id": "12345678-1234-1234-1234-123456789def",
            "agents": [{"processed": 1}, {"processed": 0}],
        },
        "CONTROLLER",
        queue,
    )

    assert sent is True
    assert len(requests) == 1
    assert any("ULTRON_KNOWLEDGE" in item["body"] for item in queue._comments)
