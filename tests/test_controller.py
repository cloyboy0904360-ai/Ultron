from ultron.agents import AGENT_OPERATIONS
from ultron.controller import Controller


class Queue:
    def __init__(self, failing_agent=None):
        self.failing_agent = failing_agent
        self.calls = []

    def list_issues(self, agent, status):
        self.calls.append((agent, status))
        if agent == self.failing_agent:
            raise RuntimeError("temporary queue read failure")
        return []

    def comments(self, issue_number):
        return []

    def add_comment(self, issue_number, body):
        raise AssertionError("idle cycle must not write comments")

    def set_status(self, issue, status):
        raise AssertionError("idle cycle must not change issue status")


def test_cycle_visits_all_sixteen_agents_once_in_stable_order():
    queue = Queue()
    controller = Controller(queue)

    result = controller.run_cycle()

    assert result["status"] == "COMPLETED"
    assert len(result["agents"]) == 16
    assert [item["agent"] for item in result["agents"]] == list(AGENT_OPERATIONS)
    assert all(item["status"] == "IDLE" for item in result["agents"])
    assert queue.calls == [(agent, status) for agent in AGENT_OPERATIONS for status in ("running", "ready")]


def test_cycle_isolates_one_agent_failure_and_continues():
    queue = Queue(failing_agent="SALES")
    controller = Controller(queue)

    result = controller.run_cycle()

    assert len(result["agents"]) == 16
    sales = next(item for item in result["agents"] if item["agent"] == "SALES")
    assert sales["status"] == "FAILED"
    assert result["status"] == "PARTIAL"
    assert result["agents"][-1]["agent"] == "AUTOMATION"


def test_cycle_rejects_unknown_agent_before_queue_access():
    queue = Queue()

    try:
        Controller(queue, agents=["NOVA", "NOT_AN_AGENT"])
    except ValueError as exc:
        assert "unknown agent" in str(exc).lower()
    else:
        raise AssertionError("unknown agent must be rejected")

    assert queue.calls == []


def test_cycle_processes_at_most_one_task_per_agent():
    queue = Queue()
    controller = Controller(queue)

    result = controller.run_cycle(max_tasks_per_agent=1)

    assert len(result["agents"]) == 16
    assert len(queue.calls) == 32


def test_cycle_rejects_unsupported_multi_task_limit():
    controller = Controller(Queue())

    try:
        controller.run_cycle(max_tasks_per_agent=2)
    except ValueError as exc:
        assert "one task per agent" in str(exc).lower()
    else:
        raise AssertionError("unsupported multi-task limit must be rejected")
