import pytest

from ultron.delegation import build_delegation_plan, make_delegated_issue_body


def test_delegation_routes_each_operation_to_its_owning_core_agent():
    plan = build_delegation_plan("REVENUE", [
        {"operation": "keyword_brief", "input": {"seed_topic": "UK pet travel", "audience": "Dog owners"}},
        {"operation": "calculate_margin", "input": {"revenue_pence": 900, "cost_pence": 300, "fees_pence": 50}},
        {"operation": "code_review_checklist", "input": {"objective": "Review queue", "files": []}},
    ])
    assert [item.target_agent for item in plan] == ["REVENUE", "FINANCE_CONTROL", "OPERATIONS"]
    assert [item.operation for item in plan] == [
        "keyword_brief", "calculate_margin", "code_review_checklist"
    ]


def test_delegation_rejects_unknown_or_malformed_tasks():
    with pytest.raises(ValueError, match="unknown operation"):
        build_delegation_plan("REVENUE", [{"operation": "send_money", "input": {}}])
    with pytest.raises(ValueError, match="exactly operation and input"):
        build_delegation_plan("REVENUE", [{"operation": "calculate_margin", "input": {}, "unsafe": True}])


def test_delegation_rejects_unknown_parent_agent():
    with pytest.raises(ValueError, match="unknown ULTRON core agent"):
        build_delegation_plan("NOVA", [{"operation": "calculate_margin", "input": {}}])


def test_delegated_issue_body_contains_parent_marker_and_strict_task_contract():
    plan = build_delegation_plan("REVENUE", [
        {"operation": "calculate_margin", "input": {"revenue_pence": 900, "cost_pence": 300, "fees_pence": 50}}
    ])
    body = make_delegated_issue_body(42, plan[0])
    assert "<!-- ULTRON_DELEGATED_FROM:42 -->" in body\n    assert "<!-- ULTRON_DELEGATION_KEY:" in body
    assert '"operation": "calculate_margin"' in body
    assert '"input": {' in body


def test_queue_creates_delegated_issue_with_one_agent_and_ready_label():
    from ultron.github_queue import GitHubQueue

    queue = GitHubQueue("token", "owner/repo")
    captured = {}

    def fake_request(method, path, payload=None):
        if method == "GET":
            return []
        captured.update(method=method, path=path, payload=payload)
        return {"number": 99, "html_url": "https://github.com/owner/repo/issues/99"}

    queue._request = fake_request
    task = build_delegation_plan("REVENUE", [
        {"operation": "calculate_margin", "input": {"revenue_pence": 900, "cost_pence": 300, "fees_pence": 50}}
    ])[0]
    created = queue.create_delegated_task(42, task)

    assert created["number"] == 99
    assert captured["method"] == "POST"
    assert captured["path"] == "/issues"
    assert captured["payload"]["labels"] == ["agent:finance", "status:ready"]
    assert "<!-- ULTRON_DELEGATED_FROM:42 -->" in captured["payload"]["body"]



def test_queue_reuses_existing_delegated_child_instead_of_creating_duplicate():
    from ultron.github_queue import GitHubQueue
    from ultron.delegation import delegation_idempotency_key

    queue = GitHubQueue("token", "owner/repo")
    task = build_delegation_plan("REVENUE", [
        {"operation": "calculate_margin", "input": {"revenue_pence": 900, "cost_pence": 300, "fees_pence": 50}}
    ])[0]
    key = delegation_idempotency_key(42, task)
    existing = {
        "number": 99,
        "author_association": "OWNER",
        "body": f"<!-- ULTRON_DELEGATION_KEY:{key} -->",
        "labels": [{"name": "agent:finance"}],
    }
    calls = []

    def fake_request(method, path, payload=None):
        calls.append((method, path))
        if method == "GET":
            return [existing]
        raise AssertionError("duplicate child issue creation was attempted")

    queue._request = fake_request
    result = queue.create_delegated_task(42, task)

    assert result["number"] == 99
    assert len(calls) == 1
    assert calls[0][0] == "GET"
