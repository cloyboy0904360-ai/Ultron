import ultron.execution
import ultron.pipeline_bootstrap


EXPECTED_STREAMS = {
    "airwise-uk",
    "trucks-ai",
    "airwise-agency",
    "builderflow-ai",
    "remote-employment",
}


def test_bootstrap_seeds_five_independent_income_streams_and_is_idempotent(tmp_path):
    database = tmp_path / "ultron.sqlite3"

    first = ultron.pipeline_bootstrap.bootstrap(database)
    assert {item["name"] for item in first} == EXPECTED_STREAMS
    assert all(item["status"] == "CREATED" for item in first)

    ledger = ultron.execution.ExecutionLedger(database)
    pipelines = {item["name"]: item for item in ledger.list_pipelines()}
    assert set(pipelines) == EXPECTED_STREAMS
    for pipeline in pipelines.values():
        task = ledger.get(pipeline["current_task_id"])
        assert task.status == "READY"
        assert task.department_id == pipeline["stages"][0]["department_id"]

    second = ultron.pipeline_bootstrap.bootstrap(database)
    assert {item["name"] for item in second} == EXPECTED_STREAMS
    assert all(item["status"] == "EXISTS" for item in second)
    assert len(ledger.list_pipelines()) == 5


def test_bootstrap_preserves_existing_legacy_pipeline_records(tmp_path):
    database = tmp_path / "ultron.sqlite3"
    ledger = ultron.execution.ExecutionLedger(database)
    ledger.create_pipeline(
        "legacy-validation",
        "Preserve an existing pipeline during portfolio migration",
        [{"department_id": "nova", "objective": "Legacy record remains intact"}],
    )

    ultron.pipeline_bootstrap.bootstrap(database)
    names = {item["name"] for item in ledger.list_pipelines()}
    assert "legacy-validation" in names
    assert EXPECTED_STREAMS.issubset(names)


def test_external_actions_in_stream_definitions_are_approval_gated(tmp_path):
    database = tmp_path / "ultron.sqlite3"
    ultron.pipeline_bootstrap.bootstrap(database)
    ledger = ultron.execution.ExecutionLedger(database)

    for pipeline in ledger.list_pipelines():
        gated_stages = [stage for stage in pipeline["stages"] if stage.get("external_action")]
        assert gated_stages
        for stage in gated_stages:
            assert stage["external_action"] is True
