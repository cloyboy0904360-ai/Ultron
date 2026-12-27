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
            "state": "open",
            "author_association": "OWNER",
            "body": FENCE + "ultron-task\n" + '{"operation":"calculate_margin","input":{"revenue_pence":900,"cost_pence":300,"fees_pence":50}}' + "\n" + FENCE,
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        }
        self.issue_status = "ready"
        self._comments = comments or []

    def list_issues(self, agent, status):
        return [self.issue] if agent == "FINANCE_CONTROL" and status == self.issue_status else []

    def get_issue(self, issue_number):
        if issue_number != self.issue["number"]:
            raise KeyError(issue_number)
        return self.issue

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

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)

    assert result["status"] == "COMPLETED"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"commands":["code"]' in evidence
    assert '"mode":"command"' in evidence
    assert '"gross_profit_pence": 550' in evidence


def test_worker_rejects_unknown_command_prefix_before_execution():
    queue = FakeQueue()
    queue.issue["body"] = "/not-a-command\n" + queue.issue["body"]

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    failure = next(item["body"] for item in queue._comments if "failure report" in item["body"])
    assert "unknown command: /not-a-command" in failure


def test_worker_records_evidence_and_marks_verified():
    queue = FakeQueue()
    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)
    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any("ULTRON_RESULT" in item["body"] and "gross_profit_pence" in item["body"] for item in queue._comments)


def test_worker_rejects_cross_agent_operation_and_reports_failure():
    queue = FakeQueue()
    queue.issue["body"] = FENCE + "ultron-task\n" + '{"operation":"draft_reply","input":{"lead_context":"x","offer":"y","next_step":"z"}}' + "\n" + FENCE
    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    assert any("failure report" in item["body"] for item in queue._comments)


def test_worker_is_idle_when_no_task_is_ready():
    queue = FakeQueue()
    queue.issue_status = "running"
    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)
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
    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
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
    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    monkeypatch.delenv("ULTRON_HEARTBEAT_URL", raising=False)
    with pytest.raises(RuntimeError, match="secret is not configured"):
        send_heartbeat({"status": "IDLE"}, "COMMERCE")


def test_send_heartbeat_rejects_non_make_endpoint(monkeypatch):
    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://example.com/hook")
    with pytest.raises(ValueError, match="Make webhook URL"):
        send_heartbeat({"status": "IDLE"}, "OPERATIONS")


def test_send_heartbeat_retries_transient_network_failure(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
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

    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    error = HTTPError("https://hook.eu1.make.com/test-secret", 400, "bad request", {}, None)
    with patch("urllib.request.urlopen", side_effect=error) as send, pytest.raises(RuntimeError, match="HTTP 400"):
        send_heartbeat({"status": "IDLE"}, "FINANCE_CONTROL")
    assert send.call_count == 1


def test_send_heartbeat_stops_after_bounded_transient_retries(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    with patch("time.sleep"), patch(
        "urllib.request.urlopen", side_effect=URLError("temporary")
    ) as send, pytest.raises(RuntimeError, match="failed after 3 attempts") as raised:
        send_heartbeat({"status": "IDLE"}, "REVENUE")

    assert send.call_count == 3
    assert "test-secret" not in str(raised.value)


def test_send_heartbeat_retries_server_http_error(monkeypatch):
    from urllib.error import HTTPError

    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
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

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "free-model")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "finance", "prompt": "Research a UK user-testing opportunity"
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
        result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)

    assert result["status"] == "NOT_VERIFIED"
    assert queue.issue_status == "blocked"
    evidence = next(item["body"] for item in queue._comments if "ULTRON_RESULT" in item["body"])
    assert '"status": "NOT_VERIFIED"' in evidence


def test_ai_analysis_rejects_unknown_input_fields():
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "finance", "prompt": "Research", "send_email": True
        }})
        + "\n" + FENCE
    )
    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)
    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"


def test_worker_passes_allowlisted_skill_id_to_ai_adapter(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "free-model")
    queue = FakeQueue()
    queue.issue["labels"] = [{"name": "agent:nova"}, {"name": "status:ready"}]
    queue.list_issues = lambda agent, status: (
        [queue.issue] if agent == "REVENUE" and status == queue.issue_status else []
    )
    prompt = "Research UK service-business prospects"
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "nova", "prompt": prompt,
            "skill_id": "lead-research-assistant",
        }})
        + "\n" + FENCE
    )
    ai_result = {
        "summary": "Prospect research summary", "findings": [],
        "next_steps": [], "limitations": ["Not independently verified"],
        "status": "NOT_VERIFIED", "external_actions_performed": False,
    }

    with patch("ultron.worker.run_analysis", return_value=ai_result) as analyse:
        result = AgentWorker("REVENUE", queue).run_once(dry_run=False)

    analyse.assert_called_once_with(
        "REVENUE", "nova", prompt, skill_id="lead-research-assistant"
    )
    assert result["status"] == "NOT_VERIFIED"
    assert queue.issue_status == "blocked"


def test_worker_dry_run_does_not_change_queue():
    queue = FakeQueue()
    worker = AgentWorker("FINANCE_CONTROL", queue)

    result = worker.run_once()

    assert result == {
        "agent": "FINANCE_CONTROL",
        "status": "DRY_RUN",
        "issue": 42,
        "operation": "calculate_margin",
        "queue_mutations": 0,
    }
    assert queue.issue_status == "ready"
    assert queue._comments == []


def test_send_heartbeat_is_disabled_by_default_even_when_url_exists(monkeypatch):
    monkeypatch.delenv("ULTRON_HEARTBEAT_ENABLED", raising=False)
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/example-token")
    with patch("urllib.request.urlopen") as send:
        result = send_heartbeat({"status": "IDLE"}, "REVENUE")
    send.assert_not_called()
    assert result == {"status": "SKIPPED_DISABLED"}


def test_worker_controls_dry_run_executes_policy_without_queue_writes():
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "operational_controls_dry_run", "input": {}})
        + "\n" + FENCE
    )
    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=True)
    assert result["status"] == "DRY_RUN"
    assert result["controls"]["external_actions_performed"] is False
    assert result["controls"]["actual_spend"] is False
    assert result["controls"]["actual_publication"] is False
    assert result["queue_mutations"] == 0
    assert queue.issue_status == "ready"
    assert queue._comments == []


def test_dry_run_never_sends_heartbeat_even_if_enabled(monkeypatch):
    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    monkeypatch.setenv("ULTRON_HEARTBEAT_URL", "https://hook.eu1.make.com/test-secret")
    with patch("urllib.request.urlopen") as send:
        result = send_heartbeat({"status": "DRY_RUN"}, "FINANCE_CONTROL")
    send.assert_not_called()
    assert result == {"status": "SKIPPED_DRY_RUN"}


def test_controls_dry_run_cli_needs_no_github_or_external_connections(monkeypatch, capsys):
    from ultron.worker import main

    monkeypatch.setattr("sys.argv", ["ultron-worker", "--controls-dry-run"])
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.setenv("ULTRON_HEARTBEAT_ENABLED", "true")
    with patch("urllib.request.urlopen") as send:
        exit_code = main()
    send.assert_not_called()
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["status"] == "DRY_RUN"
    assert output["external_actions_performed"] is False


def test_worker_executes_only_the_explicit_target_issue():
    queue = FakeQueue()

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(
        dry_run=False, issue_number=42
    )

    assert result["status"] == "COMPLETED"
    assert result["issue"] == 42
    assert queue.issue_status == "verified"
    assert any("ULTRON_RESULT" in item["body"] for item in queue._comments)


def test_worker_blocks_target_issue_without_ready_label_and_makes_no_mutations():
    queue = FakeQueue()
    queue.issue["labels"] = [
        {"name": "agent:finance"},
        {"name": "status:running"},
    ]

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(
        dry_run=False, issue_number=42
    )

    assert result["status"] == "BLOCKED"
    assert queue.issue_status == "ready"
    assert queue._comments == []


def test_worker_blocks_target_issue_owned_by_another_core_worker():
    queue = FakeQueue()
    queue.issue["labels"] = [
        {"name": "agent:sales"},
        {"name": "status:ready"},
    ]

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(
        dry_run=False, issue_number=42
    )

    assert result["status"] == "BLOCKED"
    assert queue.issue_status == "ready"
    assert queue._comments == []


def test_ai_analysis_is_blocked_without_enabled_free_provider(monkeypatch):
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "finance", "prompt": "Research a public UK opportunity"
        }})
        + "\n" + FENCE
    )
    monkeypatch.setenv("ULTRON_AI_ENABLED", "false")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("ULTRON_OPENROUTER_FREE_MODELS", raising=False)

    with patch("ultron.worker.run_analysis") as analyse:
        result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)

    analyse.assert_not_called()
    assert result["status"] == "BLOCKED"
    assert queue.issue_status == "blocked"


def test_worker_blocks_restricted_action_until_configured_owner_approves(monkeypatch):
    from ultron.approval_store import GRANT_PREFIX
    monkeypatch.setenv("ULTRON_OWNER_GITHUB_LOGIN", "cloyboy0904360-ai")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "calculate_margin", "input": {
            "_authority_action": "payment.execute",
            "_test_only": True,
            "payment_id": "PAY-1", "amount_pence": 12500, "currency": "GBP",
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50,
        }}) + "\n" + FENCE
    )
    worker = AgentWorker("FINANCE_CONTROL", queue)

    blocked = worker.run_once(dry_run=False, issue_number=42)

    assert blocked["status"] == "AWAITING_APPROVAL"
    assert queue.issue_status == "blocked"
    assert any("ULTRON_APPROVAL_REQUEST" in item["body"] for item in queue._comments)
    assert not any("gross_profit_pence" in item["body"] for item in queue._comments)

    request_comment = next(x for x in queue._comments if "ULTRON_APPROVAL_REQUEST" in x["body"])
    import re
    match = re.search(r'"approval_id":"([^"]+)"', request_comment["body"])
    assert match
    approval_id = match.group(1)
    queue.issue["labels"] = [{"name": "agent:finance"}, {"name": "status:blocked"}]
    queue._comments.append({
        "body": f'{GRANT_PREFIX}{{"approval_id":"{approval_id}"}} -->',
        "created_at": datetime.now(tz=UTC).isoformat(),
        "user": {"login": "cloyboy0904360-ai"},
        "author_association": "OWNER",
    })

    completed = worker.run_once(dry_run=False, issue_number=42)

    assert completed["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any("gross_profit_pence" in item["body"] for item in queue._comments)
    assert any('"event":"approval.consumed"' in item["body"] for item in queue._comments)
    assert any('"state":"VERIFIED"' in item["body"] for item in queue._comments)


def test_worker_rejects_approval_comment_from_non_owner(monkeypatch):
    from ultron.approval_store import GRANT_PREFIX
    monkeypatch.setenv("ULTRON_OWNER_GITHUB_LOGIN", "cloyboy0904360-ai")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "calculate_margin", "input": {
            "_authority_action": "payment.execute",
            "_test_only": True,
            "payment_id": "PAY-2", "amount_pence": 12500, "currency": "GBP",
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50,
        }}) + "\n" + FENCE
    )
    worker = AgentWorker("FINANCE_CONTROL", queue)
    result = worker.run_once(dry_run=False, issue_number=42)
    request_comment = next(x for x in queue._comments if "ULTRON_APPROVAL_REQUEST" in x["body"])
    import re
    approval_id = re.search(r'"approval_id":"([^"]+)"', request_comment["body"]).group(1)
    queue.issue["labels"] = [{"name": "agent:finance"}, {"name": "status:blocked"}]
    queue._comments.append({
        "body": f'{GRANT_PREFIX}{{"approval_id":"{approval_id}"}} -->',
        "created_at": datetime.now(tz=UTC).isoformat(),
        "user": {"login": "untrusted-user"},
        "author_association": "CONTRIBUTOR",
    })

    resumed = worker.run_once(dry_run=False, issue_number=42)

    assert result["status"] == "AWAITING_APPROVAL"
    assert resumed["status"] == "AWAITING_APPROVAL"
    assert queue.issue_status == "blocked"
    assert not any("gross_profit_pence" in item["body"] for item in queue._comments)


def test_worker_dry_run_reports_owner_gate_without_writing(monkeypatch):
    monkeypatch.setenv("ULTRON_OWNER_GITHUB_LOGIN", "cloyboy0904360-ai")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "calculate_margin", "input": {
            "_authority_action": "payment.execute",
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50,
        }}) + "\n" + FENCE
    )

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=True)

    assert result["status"] == "DRY_RUN"
    assert result["authority_decision"] == "REQUIRE_OWNER_APPROVAL"
    assert queue.issue_status == "ready"
    assert queue._comments == []


def test_worker_fails_closed_if_allowlisted_operation_is_unclassified(monkeypatch):
    from ultron.agents import AGENT_OPERATIONS
    monkeypatch.setitem(
        AGENT_OPERATIONS, "FINANCE_CONTROL",
        AGENT_OPERATIONS["FINANCE_CONTROL"] | {"new_unclassified_external_action"},
    )
    with pytest.raises(RuntimeError, match="lack an authority classification"):
        AgentWorker("FINANCE_CONTROL", FakeQueue())


def test_worker_requires_exact_authority_tag_for_side_effect_handler(monkeypatch):
    from ultron import agents
    monkeypatch.setattr(
        agents, "SAFE_READONLY_OPERATIONS",
        agents.SAFE_READONLY_OPERATIONS - {"calculate_margin"},
    )
    monkeypatch.setitem(agents.OPERATION_AUTHORITY_ACTIONS, "calculate_margin", "payment.execute")
    queue = FakeQueue()

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(dry_run=False)

    assert result["status"] == "FAILED"
    assert queue.issue_status == "failed"
    assert not any("gross_profit_pence" in item["body"] for item in queue._comments)


def test_worker_blocks_live_restricted_action_on_public_repository(monkeypatch):
    monkeypatch.setenv("ULTRON_OWNER_GITHUB_LOGIN", "cloyboy0904360-ai")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "calculate_margin", "input": {
            "_authority_action": "payment.execute",
            "payment_id": "REAL-PAYMENT-DO-NOT-EXECUTE",
            "amount_pence": 12500, "currency": "GBP",
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50,
        }}) + "\n" + FENCE
    )

    result = AgentWorker("FINANCE_CONTROL", queue).run_once(
        dry_run=False, issue_number=42
    )

    assert result["status"] == "BLOCKED"
    assert queue.issue_status == "blocked"
    assert not any("ULTRON_APPROVAL_REQUEST" in item["body"] for item in queue._comments)
    assert not any("REAL-PAYMENT-DO-NOT-EXECUTE" in item["body"] for item in queue._comments)
    assert not any("gross_profit_pence" in item["body"] for item in queue._comments)
    assert any('"state":"BLOCKED"' in item["body"] for item in queue._comments)


def test_worker_requires_approved_contract_before_delivery(monkeypatch):
    from ultron.approval_store import GRANT_PREFIX
    monkeypatch.setenv("ULTRON_OWNER_GITHUB_LOGIN", "cloyboy0904360-ai")
    queue = FakeQueue()
    queue.issue["body"] = (
        FENCE + "ultron-task\n"
        + json.dumps({"operation": "calculate_margin", "input": {
            "_authority_action": "contract.deliver",
            "_test_only": True,
            "_contract_payload": {
                "contract_id": "TEST-C-1", "scope": "synthetic test only",
                "price_pence": 12500, "currency": "GBP",
            },
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50,
        }}) + "\n" + FENCE
    )

    worker = AgentWorker("FINANCE_CONTROL", queue)
    blocked = worker.run_once(dry_run=False, issue_number=42)

    assert blocked["status"] == "AWAITING_APPROVAL"
    request_comment = next(x for x in queue._comments if "ULTRON_APPROVAL_REQUEST" in x["body"])
    import re
    approval_id = re.search(r'"approval_id":"([^"]+)"', request_comment["body"]).group(1)
    assert '"action":"contract.accept"' in request_comment["body"]
    queue.issue["labels"] = [{"name": "agent:finance"}, {"name": "status:blocked"}]
    queue._comments.append({
        "body": f'{GRANT_PREFIX}{{"approval_id":"{approval_id}"}} -->',
        "created_at": datetime.now(tz=UTC).isoformat(),
        "user": {"login": "cloyboy0904360-ai"},
        "author_association": "OWNER",
    })

    completed = worker.run_once(dry_run=False, issue_number=42)

    assert completed["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    assert any('"event":"approval.consumed"' in item["body"] for item in queue._comments)


def test_nova_worker_screens_public_opportunity_and_updates_dashboard():
    queue = FakeQueue(issue={
        "number": 42,
        "state": "open",
        "author_association": "OWNER",
        "body": FENCE + "ultron-task\n" + json.dumps({
            "operation": "screen_employment_opportunity",
            "input": {"record": {
                "opportunity_id": "job-uk-smoke-001",
                "source_url": "https://careers.example.org/jobs/uk-smoke-001",
                "captured_at": "2026-12-27T15:00:00+00:00",
                "platform": "Employer careers",
                "employer": "Example Employer",
                "title": "Remote Content Reviewer",
                "description": "Review and classify written content.",
                "eligibility": "Applicants based in the United Kingdom",
                "remote_status": "remote",
                "device_requirements": "Smartphone and browser",
                "pay_currency": "GBP",
                "pay_min_minor": 1200,
                "pay_max_minor": 1800,
                "pay_basis": "hour",
                "payout_timing": "Weekly",
                "deadline": "2027-01-15",
                "evidence_excerpt": "Remote role; UK applicants may apply.",
                "verification_status": "VERIFIED",
                "risk_flags": [],
            }},
        }) + "\n" + FENCE,
        "labels": [{"name": "agent:nova"}, {"name": "status:ready"}],
    })

    result = AgentWorker("REVENUE", queue).run_once(
        dry_run=False, issue_number=42
    )

    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"
    evidence = next(
        item["body"] for item in queue._comments
        if "ULTRON_RESULT" in item["body"]
    )
    assert "screen_employment_opportunity" in evidence
    assert '"screening_status": "QUALIFIED"' in evidence
    assert '"external_actions_performed": false' in evidence
    assert '"application_submitted": false' in evidence
    assert '"employer_contacted": false' in evidence

def test_worker_accepts_only_marked_github_actions_discovery_issue():
    queue = FakeQueue(issue={
        "number": 42,
        "state": "open",
        "author_association": "NONE",
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- ULTRON_DISCOVERY_SOURCE: govuk-find-a-job -->\n" + FENCE + "ultron-task\n" + json.dumps({
            "operation": "screen_employment_opportunity",
            "input": {"record": {
                "opportunity_id": "govuk-bot-001",
                "source_url": "https://www.jobs.service.gov.uk/jobs/bot-001",
                "captured_at": "2026-12-27T16:00:00+00:00",
                "platform": "GOV.UK Find a job",
                "employer": "Example",
                "title": "Remote Reviewer",
                "description": "Review content.",
                "eligibility": "Applicants based in the United Kingdom",
                "remote_status": "remote",
                "device_requirements": "Smartphone compatibility not stated in advert; confirm before applying.",
                "pay_currency": "GBP",
                "pay_min_minor": 1200,
                "pay_max_minor": 1500,
                "pay_basis": "HOUR",
                "payout_timing": "Not stated in the public advert; confirm before applying",
                "deadline": "Not stated",
                "evidence_excerpt": "Public listing only.",
                "verification_status": "PARTIAL",
                "risk_flags": [],
            }},
        }) + "\n" + FENCE,
        "labels": [{"name": "agent:nova"}, {"name": "status:ready"}],
    })
    result = AgentWorker("REVENUE", queue).run_once(dry_run=False, issue_number=42)
    assert result["status"] == "COMPLETED"
    assert queue.issue_status == "verified"


def test_worker_rejects_unmarked_bot_issue():
    queue = FakeQueue(issue={
        "number": 42,
        "state": "open",
        "author_association": "NONE",
        "user": {"login": "github-actions[bot]"},
        "body": FENCE + "ultron-task\n" + '{"operation":"screen_employment_opportunity","input":{}}' + "\n" + FENCE,
        "labels": [{"name": "agent:nova"}, {"name": "status:ready"}],
    })
    result = AgentWorker("REVENUE", queue).run_once(dry_run=False, issue_number=42)
    assert result["status"] == "BLOCKED"



def test_worker_supports_approved_non_openrouter_provider_without_openrouter_key(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "true")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("ULTRON_OPENROUTER_FREE_MODELS", raising=False)

    queue = FakeQueue()
    queue.issue["labels"] = [
        {"name": "agent:nova"},
        {"name": "status:ready"},
    ]
    queue.issue["body"] = (
        FENCE + "ultron-task\\n"
        + json.dumps({"operation": "ai_analysis", "input": {
            "profile_id": "nova",
            "prompt": "Research a public UK market opportunity",
        }})
        + "\\n" + FENCE
    )
    analysis = {
        "summary": "A bounded research summary",
        "findings": ["Public source evidence identified"],
        "next_steps": ["Review the source"],
        "limitations": ["Not independently verified"],
        "status": "NOT_VERIFIED",
        "external_actions_performed": False,
    }

    with patch("ultron.worker.run_analysis", return_value=analysis) as run:
        result = AgentWorker("REVENUE", queue).run_once(
            dry_run=False, issue_number=42
        )

    run.assert_called_once_with(
        "REVENUE", "nova", "Research a public UK market opportunity"
    )
    assert result["status"] == "NOT_VERIFIED"
    assert queue.issue_status == "blocked"
