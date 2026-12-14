from ultron.handoffs import HandoffRequest, create_handoff, verify_evidence
from ultron.task_runtime import TaskStatus, TaskStore


def test_handoff_creates_traceable_child_task(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    parent = store.submit("nova", "break_down_objective", {"objective": "launch"}, "parent-1")
    store.claim("nova")
    store.transition(parent.task_id, TaskStatus.RUNNING)
    child = create_handoff(
        store,
        HandoffRequest(
            parent_task_id=parent.task_id,
            from_agent="nova",
            to_agent="pm",
            operation="prioritise_tasks",
            input_data={"tasks": ["test", "release"]},
            reason="Break objective into sequenced work",
        ),
    )
    assert child.agent_id == "pm"
    assert child.status is TaskStatus.READY


def test_handoff_rejects_agent_without_target_capability(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    parent = store.submit("nova", "break_down_objective", {"objective": "x"}, "parent-2")
    store.claim("nova")
    store.transition(parent.task_id, TaskStatus.RUNNING)
    request = HandoffRequest(parent.task_id, "nova", "seo", "draft_reply", {}, "bad route")
    try:
        create_handoff(store, request)
    except PermissionError:
        pass
    else:
        raise AssertionError("target agent capability must be enforced")


def test_evidence_verification_requires_every_required_item():
    assert not verify_evidence({"tests": "passed"}, ["tests", "review"]).verified
    assert verify_evidence({"tests": "passed", "review": "approved"}, ["tests", "review"]).verified
