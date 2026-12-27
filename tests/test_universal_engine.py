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


def test_all_five_income_streams_have_exact_worker_routes():
    assert INCOME_STREAMS == {
        "airwise_uk": "COMMERCE",
        "trucks_ai": "COMMERCE",
        "airwise_agency": "REVENUE",
        "builderflow_ai": "REVENUE",
        "remote_employment": "REVENUE",
    }


def test_global_selector_picks_highest_priority_ready_task_across_streams():
    tasks = [
        issue(1, "airwise_uk", "P2", "agent:product"),
        issue(2, "airwise_agency", "P0", "agent:sales"),
        issue(3, "remote_employment", "P1", "agent:nova"),
    ]
    selected = select_next_task(tasks)
    assert selected["number"] == 2
    assert selected["stream"] == "airwise_agency"


def test_global_selector_skips_untrusted_blocked_or_unmapped_tasks():
    tasks = [
        issue(1, "airwise_uk", "P0", "agent:product", "status:blocked"),
        issue(2, "not-a-stream", "P0", "agent:ops"),
        {
            **issue(3, "builderflow_ai", "P1", "agent:sales"),
            "author_association": "CONTRIBUTOR",
        },
        issue(4, "trucks_ai", "P2", "agent:pixel"),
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
        "airwise_uk": "agent:product",
        "trucks_ai": "agent:pixel",
        "airwise_agency": "agent:sales",
        "builderflow_ai": "agent:sales",
        "remote_employment": "agent:nova",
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
                return [issue(50, "builderflow_ai", "P0", "agent:sales")]
            if worker == "COMMERCE":
                return [issue(52, "airwise_uk", "P2", "agent:product")]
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

    assert result["stream"] == "builderflow_ai"
    assert calls == [("REVENUE", True, 50)]
    assert queue.queried == [
        ("COMMERCE", "ready"),
        ("REVENUE", "ready"),
    ]



def test_engine_routes_each_of_the_five_streams_to_its_own_allowed_worker(monkeypatch):
    from ultron.universal_engine import UniversalTaskEngine

    routes = {
        "airwise_uk": ("COMMERCE", "agent:product"),
        "trucks_ai": ("COMMERCE", "agent:pixel"),
        "airwise_agency": ("REVENUE", "agent:sales"),
        "builderflow_ai": ("REVENUE", "agent:sales"),
        "remote_employment": ("REVENUE", "agent:nova"),
    }

    class Queue:
        def __init__(self, expected_worker, task):
            self.expected_worker = expected_worker
            self.task = task
            self.calls = []

        def list_issues(self, worker, status):
            if worker == self.expected_worker and status == "ready":
                return [self.task]
            return []

    class Worker:
        def __init__(self, worker, queue):
            self.worker = worker
            self.queue = queue

        def run_once(self, dry_run, issue_number):
            self.queue.calls.append((self.worker, dry_run, issue_number))
            return {"status": "DRY_RUN", "processed": 0}

    monkeypatch.setattr("ultron.worker.AgentWorker", Worker)
    for number, (stream, (expected_worker, agent)) in enumerate(routes.items(), start=100):
        queue = Queue(expected_worker, issue(number, stream, "P1", agent))
        result = UniversalTaskEngine(queue).run_once(dry_run=True)

        assert result["stream"] == stream
        assert queue.calls == [(expected_worker, True, number)]


def test_browser_gateway_blocks_unhealthy_or_failed_session_healthchecks():
    class UnhealthySession:
        def healthcheck(self):
            return False

    class FailedSession:
        def healthcheck(self):
            raise ConnectionError("session unavailable")

    assert BrowserAgentGateway(UnhealthySession()).status() == {
        "status": "BLOCKED",
        "reason": "browser_session_healthcheck_failed",
    }
    assert BrowserAgentGateway(FailedSession()).status() == {
        "status": "BLOCKED",
        "reason": "browser_session_healthcheck_failed",
    }
