from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from ultron.execution import ExecutionLedger, SharedExecutionLayer
from ultron.pipeline_bootstrap import bootstrap


def test_priority_pipelines_bootstrap_idempotently_and_progress_independently(tmp_path):
    database = tmp_path / "priority.sqlite3"

    first = bootstrap(database)
    second = bootstrap(database)

    assert {item["name"] for item in first if item["status"] == "CREATED"} == {
        "airwise-uk", "trucks-ai", "airwise-agency", "builderflow-ai", "remote-employment"
    }
    assert {item["status"] for item in second} == {"EXISTS"}

    ledger = ExecutionLedger(database)
    pipelines = {item["name"]: item for item in ledger.list_pipelines()}
    airwise = pipelines["airwise-uk"]
    agency = pipelines["airwise-agency"]

    airwise_task = ledger.get(airwise["current_task_id"])
    assert airwise_task.department_id == "nova"
    assert airwise_task.runtime_owner == "REVENUE"

    # Exercise the real execution and independent-verification boundary.
    SharedExecutionLayer(ledger).run_ai(
        airwise_task.task_id,
        provider=lambda worker, profile, prompt: {"summary": "Offer evidence gathered"},
    )
    ledger.verify(
        airwise_task.task_id,
        "auditor",
        {
            "official_product_url": "https://www.tiktok.com/view/product/1729468961013927739",
            "current_commission_evidence": "source-record",
            "current_offer_evidence": "source-record",
            "approved_claims": "claims-register",
        },
    )

    advanced_airwise = ledger.get_pipeline(airwise["pipeline_id"])
    unchanged_agency = ledger.get_pipeline(agency["pipeline_id"])
    assert advanced_airwise["current_stage_index"] == 1
    assert unchanged_agency["current_stage_index"] == 0
    assert unchanged_agency["current_task_id"] == agency["current_task_id"]


def test_concurrent_priority_bootstrap_does_not_create_duplicate_pipelines(tmp_path, monkeypatch):
    database = tmp_path / "concurrent-priority.sqlite3"
    barrier = Barrier(2)
    original = ExecutionLedger.create_pipeline

    def synchronized_create(self, name, objective, stages, **kwargs):
        if name == "airwise-uk":
            barrier.wait(timeout=5)
        return original(self, name, objective, stages, **kwargs)

    monkeypatch.setattr(ExecutionLedger, "create_pipeline", synchronized_create)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: bootstrap(database), range(2)))

    ledger = ExecutionLedger(database)
    names = [item["name"] for item in ledger.list_pipelines()]
    assert len(names) == 5
    assert len(set(names)) == 5
    assert names.count("airwise-uk") == 1
    assert names.count("airwise-agency") == 1
    assert all(
        item["status"] in {"CREATED", "EXISTS"}
        for batch in results
        for item in batch
    )
