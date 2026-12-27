import pytest

from ultron.department_lanes import (
    DEPARTMENTS,
    build_lanes,
    validate_lane_labels,
)


def test_every_registered_profile_has_three_independent_lanes():
    lanes = build_lanes()
    assert len(lanes) == 9 * 3
    assert len({lane.queue_key for lane in lanes}) == 27
    assert {(lane.profile_id, lane.department) for lane in lanes} == {
        (profile, department)
        for profile in ("nova", "forge", "sales", "ops", "finance", "pixel", "pm", "guardian", "seo")
        for department in DEPARTMENTS
    }


def test_lane_has_stable_profile_and_department_queue_labels():
    lane = next(lane for lane in build_lanes() if lane.profile_id == "nova" and lane.department == "research")
    assert lane.labels == ("agent:nova", "department:research")
    assert lane.queue_key == "nova:research"


def test_lane_label_validation_rejects_cross_department_and_cross_profile_tasks():
    assert validate_lane_labels(
        ["agent:nova", "department:research", "status:ready"], "nova", "research"
    )
    assert not validate_lane_labels(
        ["agent:sales", "department:research", "status:ready"], "nova", "research"
    )
    assert not validate_lane_labels(
        ["agent:nova", "department:marketing", "status:ready"], "nova", "research"
    )


def test_unknown_department_is_rejected():
    with pytest.raises(ValueError, match="unknown department"):
        build_lanes(departments=("marketing", "research", "publishing"))


def test_department_worker_seeds_one_airwise_task_when_lane_is_idle():
    from ultron.department_lanes import DepartmentWorker

    class Queue:
        def __init__(self):
            self.created = []
            self.ensured = []

        def ensure_labels(self, labels):
            self.ensured.extend(labels)

        def list_department_issues(self, profile_id, department, status):
            return []

        def create_department_issue(self, profile_id, department, title, body):
            self.created.append((profile_id, department, title, body))
            return {"number": 700}

    queue = Queue()
    lane = next(lane for lane in build_lanes() if lane.queue_key == "nova:marketing")
    DepartmentWorker(lane, queue)._seed_if_idle()

    assert len(queue.created) == 1
    profile, department, title, body = queue.created[0]
    assert (profile, department) == ("nova", "marketing")
    assert "AIRWISE UK" in title
    assert "1729468961013927739" in body
    assert "ultron-task" in body


def test_department_worker_does_not_duplicate_an_existing_ready_task():
    from ultron.department_lanes import DepartmentWorker

    class Queue:
        def __init__(self):
            self.created = []

        def ensure_labels(self, labels):
            pass

        def list_department_issues(self, profile_id, department, status):
            return [{"number": 701}] if status == "ready" else []

        def create_department_issue(self, *args):
            self.created.append(args)

    queue = Queue()
    lane = next(lane for lane in build_lanes() if lane.queue_key == "nova:research")
    DepartmentWorker(lane, queue)._seed_if_idle()
    assert queue.created == []


def test_department_worker_does_not_seed_over_a_failed_task():
    from ultron.department_lanes import DepartmentWorker

    class Queue:
        def __init__(self):
            self.created = []

        def ensure_labels(self, labels):
            pass

        def list_department_issues(self, profile_id, department, status):
            return [{"number": 702}] if status == "failed" else []

        def create_department_issue(self, *args):
            self.created.append(args)

    queue = Queue()
    lane = next(lane for lane in build_lanes() if lane.queue_key == "nova:development")
    DepartmentWorker(lane, queue)._seed_if_idle()
    assert queue.created == []


def test_department_worker_does_not_seed_over_a_blocked_not_verified_task():
    from ultron.department_lanes import DepartmentWorker

    class Queue:
        def __init__(self):
            self.created = []

        def ensure_labels(self, labels):
            pass

        def list_department_issues(self, profile_id, department, status):
            return [{"number": 703}] if status == "blocked" else []

        def create_department_issue(self, *args):
            self.created.append(args)

    queue = Queue()
    lane = next(lane for lane in build_lanes() if lane.queue_key == "nova:marketing")
    DepartmentWorker(lane, queue)._seed_if_idle()
    assert queue.created == []
