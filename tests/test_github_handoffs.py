import pytest

from ultron.github_handoffs import create_handoff_issue


class FakeQueue:
    def __init__(self):
        self.issues = []
        self.comments = []
        self.parent_status = None

    def _request(self, method, path, payload=None):
        if method == "GET":
            return list(self.issues)
        if method == "POST" and path == "/issues":
            issue = {"number": len(self.issues) + 100, **payload}
            self.issues.append(issue)
            return issue
        raise AssertionError((method, path))

    def set_status(self, issue, status):
        self.parent_status = status

    def add_comment(self, issue_number, body):
        self.comments.append((issue_number, body))


def parent_issue():
    return {
        "number": 42,
        "body": "",
        "labels": [{"name": "agent:nova"}, {"name": "status:running"}],
    }


def test_github_handoff_creates_child_issue_with_trace_and_task_contract():
    queue = FakeQueue()
    child = create_handoff_issue(
        queue, parent_issue(), "nova", "pm", "prioritise_tasks",
        {"tasks": ["verify", "release"]}, "Sequence the work",
    )
    assert child["labels"] == ["agent:pm", "status:ready"]
    assert "ULTRON_HANDOFF_TRACE [\"nova\",\"pm\"]" in child["body"]
    assert "ultron-task" in child["body"]
    assert queue.comments[0][0] == 42
    assert queue.parent_status == "handoff"


def test_github_handoff_is_idempotent_for_same_parent_and_request():
    queue = FakeQueue()
    first = create_handoff_issue(
        queue, parent_issue(), "nova", "pm", "prioritise_tasks",
        {"tasks": ["verify"]}, "Sequence the work",
    )
    second = create_handoff_issue(
        queue, parent_issue(), "nova", "pm", "prioritise_tasks",
        {"tasks": ["verify"]}, "Sequence the work",
    )
    assert first["number"] == second["number"]
    assert len(queue.issues) == 1


def test_github_handoff_rejects_cycles_and_wrong_source():
    queue = FakeQueue()
    with pytest.raises(ValueError, match="cycle"):
        create_handoff_issue(
            queue, parent_issue(), "nova", "nova", "break_down_objective",
            {"objective": "again"}, "cycle",
        )
    wrong_parent = {
        "number": 43,
        "body": "",
        "labels": [{"name": "agent:seo"}],
    }
    with pytest.raises(PermissionError, match="source must own"):
        create_handoff_issue(
            queue, wrong_parent, "nova", "pm", "prioritise_tasks",
            {"tasks": ["x"]}, "wrong source",
        )
