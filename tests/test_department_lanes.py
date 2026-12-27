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
        for profile in {"nova", "forge", "sales", "ops", "finance", "pixel", "pm", "guardian", "seo"}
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
