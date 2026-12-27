from ultron.universal_engine import (
    INCOME_STREAMS,
    BrowserAgentGateway,
    select_next_task,
)


def issue(number, stream, priority="P2", agent="agent:ops", status="status:ready"):
    return {
        "number": number,
        "state": "open",
        "author_association": "OWNER",
        "labels": [
            {"name": f"stream:{stream}"},
            {"name": f"priority:{priority}"},
            {"name": agent},
            {"name": status},
        ],
        "created_at": f"2026-12-27T10:{number:02d}:00Z",
    }


def test_all_five_income_streams_have_independent_worker_routes():
    assert set(INCOME_STREAMS) == {
        "business_turnaround_deals",
        "digital_asset_recovery",
        "quick_service_revenue",
        "ecommerce_sales",
        "digital_products_content",
    }
    assert all(INCOME_STREAMS.values())


def test_global_selector_picks_highest_priority_ready_task_across_streams():
    tasks = [
        issue(1, "ecommerce_sales", "P2", "agent:product"),
        issue(2, "business_turnaround_deals", "P0", "agent:sales"),
        issue(3, "digital_asset_recovery", "P1", "agent:ops"),
    ]
    selected = select_next_task(tasks)
    assert selected["number"] == 2
    assert selected["stream"] == "business_turnaround_deals"


def test_global_selector_skips_untrusted_blocked_or_unmapped_tasks():
    tasks = [
        issue(1, "ecommerce_sales", "P0", "agent:product", "status:blocked"),
        issue(2, "not-a-stream", "P0", "agent:ops"),
        {
            **issue(3, "quick_service_revenue", "P1", "agent:sales"),
            "author_association": "CONTRIBUTOR",
        },
        issue(4, "digital_products_content", "P2", "agent:pixel"),
    ]
    selected = select_next_task(tasks)
    assert selected["number"] == 4


def test_selector_returns_none_when_no_eligible_work_exists():
    assert select_next_task([]) is None


def test_browser_gateway_fails_closed_without_authorized_session():
    gateway = BrowserAgentGateway()
    result = gateway.status()
    assert result["status"] == "BLOCKED"
    assert result["reason"] == "authorized_browser_session_not_configured"

def test_each_income_stream_selects_its_own_queue_identity():
    stream_agents = {
        "business_turnaround_deals": "agent:sales",
        "digital_asset_recovery": "agent:ops",
        "quick_service_revenue": "agent:growth",
        "ecommerce_sales": "agent:product",
        "digital_products_content": "agent:pixel",
    }
    for number, (stream, agent) in enumerate(stream_agents.items(), start=10):
        selected = select_next_task([issue(number, stream, "P1", agent)])
        assert selected is not None
        assert selected["stream"] == stream
        assert selected["worker"] == INCOME_STREAMS[stream]


def test_browser_gateway_accepts_only_a_healthy_authorized_adapter():
    class AuthorizedSession:
        def healthcheck(self):
            return True

    gateway = BrowserAgentGateway(AuthorizedSession())
    assert gateway.status() == {
        "status": "READY",
        "reason": "authorized_browser_session_available",
    }
    assert isinstance(gateway.require_session(), AuthorizedSession)

def test_engine_collects_stream_queues_then_executes_only_one_selected_task(monkeypatch):
    from ultron.universal_engine import UniversalTaskEngine

    class Queue:
        def __init__(self):
            self.queried = []

        def list_issues(self, worker, status):
            self.queried.append((worker, status))
            if worker == "REVENUE":
                return [issue(50, "quick_service_revenue", "P0", "agent:growth")]
            if worker == "OPERATIONS":
                return [issue(51, "digital_asset_recovery", "P1", "agent:ops")]
            if worker == "COMMERCE":
                return [issue(52, "ecommerce_sales", "P2", "agent:product")]
            return []

    calls = []

    class Worker:
        def __init__(self, worker, queue):
            self.worker = worker

        def run_once(self, dry_run, issue_number):
            calls.append((self.worker, dry_run, issue_number))
            return {"status": "DRY_RUN", "processed": 0}

    monkeypatch.setattr("ultron.worker.AgentWorker", Worker)
    queue = Queue()
    result = UniversalTaskEngine(queue).run_once(dry_run=True)

    assert result["stream"] == "quick_service_revenue"
    assert calls == [("REVENUE", True, 50)]
    assert queue.queried == [
        ("COMMERCE", "ready"),
        ("OPERATIONS", "ready"),
        ("REVENUE", "ready"),
    ]
