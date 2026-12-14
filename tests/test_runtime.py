from ultron.runtime import run_one, submit_task
from ultron.task_runtime import TaskStatus, TaskStore


def test_end_to_end_task_is_executed_and_verified_with_evidence(tmp_path):
    store = TaskStore(tmp_path / "runtime.sqlite")
    task = submit_task(
        store, "finance", "calculate_margin",
        {"revenue_pence": 1000, "cost_pence": 300, "fees_pence": 50},
        "runtime-1",
    )
    result = run_one(store, "finance")
    assert result.status is TaskStatus.VERIFIED
    assert result.output["gross_profit_pence"] == 650
    assert store.get(task.task_id).status is TaskStatus.VERIFIED


def test_runtime_marks_incomplete_evidence_blocked(tmp_path):
    store = TaskStore(tmp_path / "runtime.sqlite")
    task = submit_task(
        store, "ops", "fulfilment_readiness",
        {
            "payment_verified": False,
            "supplier_stock_verified": False,
            "delivery_method_verified": False,
            "customer_address_present": False,
        },
        "runtime-2",
    )
    result = run_one(store, "ops")
    assert result.status is TaskStatus.BLOCKED
    assert store.get(task.task_id).status is TaskStatus.BLOCKED


def test_runtime_returns_none_when_agent_has_no_work(tmp_path):
    store = TaskStore(tmp_path / "runtime.sqlite")
    assert run_one(store, "nova") is None


def test_runtime_does_not_execute_another_agents_task(tmp_path):
    store = TaskStore(tmp_path / "runtime.sqlite")
    submit_task(store, "seo", "keyword_brief", {"seed_topic": "x", "audience": "y"}, "runtime-3")
    assert run_one(store, "sales") is None
    assert run_one(store, "seo").status is TaskStatus.VERIFIED
