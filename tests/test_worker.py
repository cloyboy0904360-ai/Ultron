import json
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from ultron.agent_registry import AGENTS
from ultron.worker import AgentWorker, parse_task, send_heartbeat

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
        assigned = [
            label["name"].removeprefix("agent:")
            for label in self.issue.get("labels", [])
            if label["name"].startswith("agent:")
        ]
        return [self.issue] if assigned == [agent] and status == self.issue_status else []

    def comments(self, issue_number):
        return list(self._comments)

    def add_comment(self, issue_number, body):
        self._comments.append({"body": body, "created_at": datetime.now(tz=UTC).isoformat()})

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

    result = AgentWorker("finance", queue).run_once()

    assert result["status"] == "COMPLETED"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"commands":["code"]' in evidence
    assert '"mode":"command"' in evidence
    assert '"gross_profit_pence": 550' in evidence


def test_worker_rejects_unknown_command_prefix_before_execution():
    queue = FakeQueue()
    queue.issue["body"] = "/not-a-command\n" + queue.issue["body"]

    result = AgentWorker("finance", queue).run_once()

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "unknown command: /not-a-command" in failure


def test_worker_records_evidence_and_marks_verified():
    queue = FakeQueue()
    result = AgentWorker("finance", queue).run_once()
    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any("ULTRON_RESULT" in item["body"] and "gross_profit_pence" in item["body"] for item in queue._comments)


def test_worker_rejects_cross_agent_operation_and_reports_failure():
    queue = FakeQueue()
    queue.issue["body"] = FENCE + "ultron-task\n" + '{"operation":"draft_reply","input":{"lead_context":"x","offer":"y","next_step":"z"}}' + "\n" + FENCE
    result = AgentWorker("finance", queue).run_once()
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    assert any("failure report" in item["body"] for item in queue._comments)


def test_worker_is_idle_when_no_task_is_ready():
    queue = FakeQueue()
    queue.issue_status = "running"
    result = AgentWorker("finance", queue).run_once()
    assert result == {"agent": "finance", "status": "IDLE", "processed": 0}


def test_worker_reclaims_stale_lease():
    old = (datetime.now(tz=UTC) - timedelta(minutes=45)).isoformat()
    queue = FakeQueue()
    queue.issue_status = "running"
    queue._comments.append({
        "body": "<!-- ULTRON_LEASE " + '{"run_id":"old-run"}' + " -->",
        "created_at": old,
    })
    worker = AgentWorker("finance", queue)
    worker._recover_stale_leases()
    assert queue.issue_status == "ready"
    assert any("Expired finance lease reclaimed" in item["body"] for item in queue._comments)


def test_worker_accepts_all_sixteen_independently_and_rejects_group_aliases():
    assert len(AGENTS) == 16
    for agent in AGENTS:
        worker = AgentWorker(agent, FakeQueue())
        assert worker.agent == agent
    with pytest.raises(KeyError, match="unknown agent"):
        AgentWorker("REVENUE", FakeQueue())


def test_send_heartbeat_posts_four_agent_run_and_status(monkeypatch):
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/example-token")
    monkeypatch.setenv("GITHUB_RUN_ID", "12345")
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    with patch("urllib.request.urlopen", return_value=Response()) as send:
        send_heartbeat({"status": "IDLE", "processed": 0}, "nova")

    request = send.call_args.args[0]
    payload = json.loads(request.data.decode("utf-8"))
    assert request.get_method() == "POST"
    assert payload["agent"] == "nova"
    assert payload["status"] == "IDLE"
    assert payload["workflow_run_id"] == "12345"
    assert payload["repository"] == "owner/repo"
    assert payload["processed"] == 0


def test_send_heartbeat_uses_github_step_summary_without_make_secret(monkeypatch, tmp_path):
    monkeypatch.delenv("ULTRON_HEARTBEAT_URL", raising=False)
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    send_heartbeat({"status": "IDLE", "processed": 0}, "product")
    assert "ULTRON heartbeat: product" in summary.read_text(encoding="utf-8")


def test_send_heartbeat_rejects_non_make_endpoint(monkeypatch):
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://example.com/hook")
    with pytest.raises(ValueError, match="Make webhook URL"):
        send_heartbeat({"status": "IDLE"}, "forge")


def test_send_heartbeat_retries_transient_network_failure(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    with patch("time.sleep"), patch(
        "urllib.request.urlopen", side_effect=[URLError("temporary"), Response()]
    ) as send:
        send_heartbeat({"status": "IDLE", "processed": 0}, "forge")
    assert send.call_count == 2


def test_send_heartbeat_does_not_retry_permanent_http_error(monkeypatch):
    from urllib.error import HTTPError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    error = HTTPError("https://hook.eu1.make.com/test-secret", 400, "bad request", {}, None)
    with patch("urllib.request.urlopen", side_effect=error) as send, pytest.raises(RuntimeError, match="HTTP 400"):
        send_heartbeat({"status": "IDLE"}, "finance")
    assert send.call_count == 1


def test_send_heartbeat_stops_after_bounded_transient_retries(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    with patch("time.sleep"), patch(
        "urllib.request.urlopen", side_effect=URLError("temporary")
    ) as send, pytest.raises(RuntimeError, match="failed after 3 attempts") as raised:
        send_heartbeat({"status": "IDLE"}, "nova")

    assert send.call_count == 3
    assert "test-secret" not in str(raised.value)


def test_send_heartbeat_retries_server_http_error(monkeypatch):
    from urllib.error import HTTPError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    transient = HTTPError("https://hook.eu1.make.com/test-secret", 503, "unavailable", {}, None)
    with patch("time.sleep"), patch(
        "urllib.request.urlopen", side_effect=[transient, Response()]
    ) as send:
        send_heartbeat({"status": "IDLE"}, "product")

    assert send.call_count == 2


def test_worker_keeps_incomplete_fulfilment_evidence_blocked():
    queue = FakeQueue()
    queue.issue["labels"] = [{"name": "agent:ops"}, {"name": "status:ready"}]
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + '{"operation":"fulfilment_readiness","input":{"payment_verified":false,"supplier_stock_verified":false,"delivery_method_verified":false,"customer_address_present":false}}'
        + "\n" + FENCE
    )
    result = AgentWorker("ops", queue).run_once()
    assert result["status"] == "BLOCKED"
    assert queue.issue_status == "blocked"
