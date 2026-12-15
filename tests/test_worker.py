import json
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from ultron.agents import AGENT_OPERATIONS
from ultron.worker import AgentWorker, parse_task, send_heartbeat

FENCE = chr(96) * 3


class FakeQueue:
    def __init__(self, issue=None, comments=None):
        self.issue = issue or {
            "number": 42,
            "body": FENCE + "ultron-task\n" + '{"operation":"calculate_margin","input":{"marketplace":"ebay","revenue_pence":900,"cost_pence":300,"fees_pence":50}}' + "\n" + FENCE,
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        }
        self.issue_status = "ready"
        self._comments = comments or []

    def list_issues(self, agent, status):
        expected_label = {"FINANCE_CONTROL": "agent:finance", "COMMERCE": "agent:ops"}.get(agent)
        issue_labels = {label["name"] for label in self.issue.get("labels", [])}
        return [self.issue] if expected_label in issue_labels and status == self.issue_status else []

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

    result = AgentWorker("FINANCE_CONTROL", queue).run_once()

    assert result["status"] == "COMPLETED"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"commands":["code"]' in evidence
    assert '"mode":"command"' in evidence
    assert '"gross_profit_pence": 550' in evidence


def test_worker_rejects_unknown_command_prefix_before_execution():
    queue = FakeQueue()
    queue.issue["body"] = "/not-a-command\n" + queue.issue["body"]

    result = AgentWorker("FINANCE_CONTROL", queue).run_once()

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "unknown command: /not-a-command" in failure


def test_worker_records_evidence_and_marks_verified():
    queue = FakeQueue()
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any("ULTRON_RESULT" in item["body"] and "gross_profit_pence" in item["body"] for item in queue._comments)


def test_commerce_worker_executes_read_only_marketplace_snapshot(monkeypatch):
    from ultron import marketplaces

    queue = FakeQueue()
    queue.issue["labels"] = [{"name": "agent:ops"}, {"name": "status:ready"}]
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + '{"operation":"marketplace_snapshot","input":{}}'
        + "\n" + FENCE
    )
    expected = {
        "status": "LIVE_READ_ONLY_DATA",
        "etsy": {"source": "etsy-live", "read_only": True},
        "ebay": {"source": "ebay-live", "read_only": True},
        "external_actions_performed": False,
    }
    monkeypatch.setattr(marketplaces, "read_marketplace_snapshot", lambda: expected)

    result = AgentWorker("COMMERCE", queue).run_once()

    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert "LIVE_READ_ONLY_DATA" in evidence
    assert "external_actions_performed" in evidence


def test_worker_rejects_cross_agent_operation_and_reports_failure():
    queue = FakeQueue()
    queue.issue["body"] = FENCE + "ultron-task\n" + '{"operation":"draft_reply","input":{"marketplace":"etsy","lead_context":"x","offer":"y","next_step":"z"}}' + "\n" + FENCE
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    assert any("failure report" in item["body"] for item in queue._comments)


def test_worker_is_idle_when_no_task_is_ready():
    queue = FakeQueue()
    queue.issue_status = "running"
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result == {"agent": "FINANCE_CONTROL", "status": "IDLE", "processed": 0}


def test_worker_reclaims_stale_lease():
    old = (datetime.now(tz=UTC) - timedelta(minutes=45)).isoformat()
    queue = FakeQueue()
    queue.issue_status = "running"
    queue._comments.append({
        "body": "<!-- ULTRON_LEASE " + '{"run_id":"old-run"}' + " -->",
        "created_at": old,
    })
    worker = AgentWorker("FINANCE_CONTROL", queue)
    worker._recover_stale_leases()
    assert queue.issue_status == "ready"
    assert any("Expired FINANCE_CONTROL lease reclaimed" in item["body"] for item in queue._comments)


def test_worker_accepts_only_four_core_agent_names():
    assert set(AGENT_OPERATIONS) == {"REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"}
    for agent in AGENT_OPERATIONS:
        worker = AgentWorker(agent, FakeQueue())
        assert worker.agent == agent
    with pytest.raises(ValueError, match="unknown ULTRON core agent"):
        AgentWorker("NOVA", FakeQueue())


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
        send_heartbeat({"status": "IDLE", "processed": 0}, "REVENUE")

    request = send.call_args.args[0]
    payload = json.loads(request.data.decode("utf-8"))
    assert request.get_method() == "POST"
    assert payload["agent"] == "REVENUE"
    assert payload["status"] == "IDLE"
    assert payload["workflow_run_id"] == "12345"
    assert payload["repository"] == "owner/repo"
    assert payload["processed"] == 0


def test_send_heartbeat_fails_closed_without_secret(monkeypatch):
    monkeypatch.delenv("ULTRON_HEARTBEAT_URL", raising=False)
    with pytest.raises(RuntimeError, match="secret is not configured"):
        send_heartbeat({"status": "IDLE"}, "COMMERCE")


def test_send_heartbeat_rejects_non_make_endpoint(monkeypatch):
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://example.com/hook")
    with pytest.raises(ValueError, match="Make webhook URL"):
        send_heartbeat({"status": "IDLE"}, "OPERATIONS")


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
        send_heartbeat({"status": "IDLE", "processed": 0}, "OPERATIONS")
    assert send.call_count == 2


def test_send_heartbeat_does_not_retry_permanent_http_error(monkeypatch):
    from urllib.error import HTTPError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    error = HTTPError("https://hook.eu1.make.com/test-secret", 400, "bad request", {}, None)
    with patch("urllib.request.urlopen", side_effect=error) as send, pytest.raises(RuntimeError, match="HTTP 400"):
        send_heartbeat({"status": "IDLE"}, "FINANCE_CONTROL")
    assert send.call_count == 1


def test_send_heartbeat_stops_after_bounded_transient_retries(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    with patch("time.sleep"), patch(
        "urllib.request.urlopen", side_effect=URLError("temporary")
    ) as send, pytest.raises(RuntimeError, match="failed after 3 attempts") as raised:
        send_heartbeat({"status": "IDLE"}, "REVENUE")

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
        send_heartbeat({"status": "IDLE"}, "COMMERCE")

    assert send.call_count == 2


def test_ai_analysis_is_recorded_as_unverified_and_blocks_queue(monkeypatch):
    from unittest.mock import patch

    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "finance", "prompt": "Research an Etsy seller workflow", "marketplace": "etsy"
        }})
        + "\n" + FENCE
    )
    ai_result = {
        "summary": "A research summary",
        "findings": [],
        "next_steps": [],
        "limitations": ["Not independently verified"],
        "status": "NOT_VERIFIED",
        "external_actions_performed": False,
    }
    with patch("ultron.worker.run_analysis", return_value=ai_result):
        result = AgentWorker("FINANCE_CONTROL", queue).run_once()

    assert result["status"] == "NOT_VERIFIED"
    assert queue.issue_status == "blocked"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"status": "NOT_VERIFIED"' in evidence


def test_ai_analysis_rejects_unknown_input_fields():
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "finance", "prompt": "Research", "send_email": True, "marketplace": "etsy"
        }})
        + "\n" + FENCE
    )
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"



def test_worker_rejects_tasks_without_an_etsy_or_ebay_scope():
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + '{"operation":"calculate_margin","input":{"revenue_pence":900,"cost_pence":300,"fees_pence":50}}'
        + "\n" + FENCE
    )
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result["status"] == "FAILED"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "must explicitly declare marketplace" in failure


def test_worker_rejects_non_etsy_ebay_scope():
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + '{"operation":"calculate_margin","input":{"marketplace":"shopify","revenue_pence":900,"cost_pence":300,"fees_pence":50}}'
        + "\n" + FENCE
    )
    result = AgentWorker("FINANCE_CONTROL", queue).run_once()
    assert result["status"] == "FAILED"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "only Etsy and eBay are in scope" in failure



def test_parse_task_accepts_nested_json_input():
    body = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "marketplace_snapshot", "input": {}})
        + "\n" + FENCE
    )
    operation, data = parse_task(body)
    assert operation == "marketplace_snapshot"
    assert data == {}
