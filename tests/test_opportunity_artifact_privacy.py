from pathlib import Path


def test_public_opportunity_workflow_does_not_upload_sqlite_databases():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "opportunity-intake.yml"
    ).read_text(encoding="utf-8")
    artifact_step = workflow.split("name: Upload opportunity evidence report", 1)[1]

    assert "data/ultron.sqlite3" not in artifact_step
    assert "data/opportunities.sqlite3" not in artifact_step
