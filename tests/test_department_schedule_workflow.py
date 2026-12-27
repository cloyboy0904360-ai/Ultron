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
    assert "ultron-department-${{ matrix.profile }}-${{ matrix.department }}" in workflow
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
