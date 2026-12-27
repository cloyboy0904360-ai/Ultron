from pathlib import Path


def test_fifteen_minute_schedule_runs_all_27_specialist_department_lanes():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "agent-runtime.yml"
    ).read_text(encoding="utf-8")

    assert "- cron: \"*/15 * * * *\"" in workflow
    assert "  department_workers:" in workflow
    assert "github.event.schedule == '*/15 * * * *'" in workflow
    assert "max-parallel: 9" in workflow
    assert "profile: [nova, forge, sales, ops, finance, pixel, pm, guardian, seo]" in workflow
    assert "department: [marketing, research, development]" in workflow
    assert "ultron-department-${{ matrix.profile }}-department:${{ matrix.department }}" in workflow
    assert (
        'python -m ultron.department_lanes --profile "$ULTRON_PROFILE" '
        '--department "$ULTRON_DEPARTMENT" --execute'
    ) in workflow


def test_department_schedule_is_separate_from_public_discovery_and_core_workers():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "agent-runtime.yml"
    ).read_text(encoding="utf-8")

    department_job = workflow.split("  department_workers:", 1)[1].split(
        "  scheduled_workers:", 1
    )[0]
    assert "github.event.schedule == '*/15 * * * *'" in department_job
    assert "17 */6 * * *" not in department_job
    assert "ULTRON_AI_ENABLED: 'false'" in department_job
    assert "ULTRON_HEARTBEAT_ENABLED: 'false'" in department_job
    assert "--execute" in department_job



def test_department_schedule_requires_explicit_enablement():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "agent-runtime.yml"
    ).read_text(encoding="utf-8")

    department_job = workflow.split("  department_workers:", 1)[1].split(
        "  scheduled_workers:", 1
    )[0]
    assert "vars.ULTRON_DEPARTMENT_SCHEDULE_ENABLED == 'true'" in department_job

def test_issue_and_scheduled_department_runs_share_the_same_lane_lock():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "agent-runtime.yml"
    ).read_text(encoding="utf-8")
    issue_worker = workflow.split("  issue_worker:", 1)[1].split(
        "  nova_public_discovery:", 1
    )[0]
    scheduled_workers = workflow.split("  department_workers:", 1)[1].split(
        "  scheduled_workers:", 1
    )[0]

    assert "group: >-" in issue_worker
    assert "github.event.issue.labels.*.name" in issue_worker
    assert "ultron-department-${{" in issue_worker
    assert "${{ github.event.label.name }}" in issue_worker
    assert (
        "group: ultron-department-${{ matrix.profile }}-department:${{ matrix.department }}"
        in scheduled_workers
    )

    for profile in ["nova", "forge", "sales", "ops", "finance", "pixel", "pm", "guardian", "seo"]:
        assert f"&& '{profile}')" in issue_worker
        assert f"agent:{profile}" in issue_worker

