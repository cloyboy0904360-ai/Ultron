import pytest

from ultron.execution import ExecutionLedger, SharedExecutionLayer

AUDITOR_SECRET = "test-only-auditor-signing-secret-32-bytes"


def auditor_signature(task_id, evidence, secret=AUDITOR_SECRET):
    import hashlib
    import hmac
    import json

    canonical = json.dumps(evidence, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    message = f"{task_id}\\nauditor\\n{digest}".encode()
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def make_layer(tmp_path):
    ledger = ExecutionLedger(tmp_path / "ultron-ledger.sqlite3")
    return ledger, SharedExecutionLayer(ledger)


@pytest.mark.parametrize(
    "department,worker",
    [
        ("nova", "REVENUE"), ("sales", "REVENUE"), ("atlas", "REVENUE"), ("support", "REVENUE"), ("scout", "REVENUE"),
        ("pixel", "COMMERCE"), ("publisher", "COMMERCE"),
        ("forge", "OPERATIONS"), ("ops", "OPERATIONS"),
        ("finance", "FINANCE_CONTROL"), ("sentinel", "FINANCE_CONTROL"),
        ("auditor", "FINANCE_CONTROL"), ("legal", "FINANCE_CONTROL"),
        ("data", "FINANCE_CONTROL"),
    ],
)
def test_department_routes_to_one_of_four_bounded_workers(tmp_path, department, worker):
    _, layer = make_layer(tmp_path)
    assert layer.route(department) == worker



def test_ledger_database_is_private_and_rejects_public_parent_directory(tmp_path):
    import os
    import stat

    if os.name != "posix":
        pytest.skip("POSIX file permission semantics required")
    private_dir = tmp_path / "private-ledger"
    private_dir.mkdir(mode=0o700)
    database = private_dir / "ledger.sqlite3"

    ExecutionLedger(database)

    assert stat.S_IMODE(private_dir.stat().st_mode) & 0o077 == 0
    assert stat.S_IMODE(database.stat().st_mode) == 0o600

    public_dir = tmp_path / "public-ledger"
    public_dir.mkdir(mode=0o755)
    public_dir.chmod(0o755)
    with pytest.raises(PermissionError, match="must be private"):
        ExecutionLedger(public_dir / "ledger.sqlite3")


def test_task_persists_across_ledger_instances(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("nova", "Research one UK zero-cost opportunity", {"region": "UK"})
    reopened = ExecutionLedger(tmp_path / "ultron-ledger.sqlite3")
    restored = reopened.get(task.task_id)
    assert restored.department_id == "nova"
    assert restored.runtime_owner == "REVENUE"
    assert restored.status == "READY"
    assert restored.inputs == {"region": "UK"}


def test_worker_cannot_claim_another_workers_task(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("nova", "Research an opportunity")
    with pytest.raises(PermissionError, match="different bounded worker"):
        ledger.claim(task.task_id, "COMMERCE")


def test_external_action_stays_awaiting_approval(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("publisher", "Publish approved asset", external_action=True)
    assert task.status == "AWAITING_APPROVAL"
    with pytest.raises(PermissionError, match="owner approval"):
        ledger.claim(task.task_id, "COMMERCE")


def test_ai_output_is_not_verified_until_auditor_checks_evidence(tmp_path, monkeypatch):
    ledger, layer = make_layer(tmp_path)
    task = ledger.submit(
        "nova", "Find a qualifying opportunity",
        required_evidence=["primary_source_url", "uk_eligibility"],
    )

    def fake_provider(worker, profile_id, prompt):
        assert worker == "REVENUE"
        assert profile_id == "nova"
        assert "primary_source_url" in prompt
        return {"summary": "One candidate", "findings": [], "next_steps": [],
                "limitations": ["Demand not confirmed"]}

    result = layer.run_ai(task.task_id, provider=fake_provider)
    assert result.status == "NOT_VERIFIED"
    with pytest.raises(PermissionError, match="AUDITOR"):
        ledger.verify(task.task_id, "nova", {
            "primary_source_url": "https://example.org", "uk_eligibility": "UK"
        }, signature="0" * 64)
    monkeypatch.setenv("ULTRON_AUDITOR_HMAC_SECRET", AUDITOR_SECRET)
    incomplete_evidence = {"primary_source_url": "https://example.org"}
    incomplete = ledger.verify(
        task.task_id, "auditor", incomplete_evidence,
        signature=auditor_signature(task.task_id, incomplete_evidence),
    )
    assert incomplete.status == "NOT_VERIFIED"
    verified_evidence = {
        "primary_source_url": "https://example.org",
        "uk_eligibility": "UK eligibility confirmed from source",
    }
    verified = ledger.verify(
        task.task_id, "auditor", verified_evidence,
        signature=auditor_signature(task.task_id, verified_evidence),
    )
    assert verified.status == "VERIFIED"
    assert [event["event"] for event in ledger.events(task.task_id)][-1] == (
        "task.independently_verified"
    )



def test_auditor_signature_is_required_and_bound_to_exact_evidence(tmp_path, monkeypatch):
    ledger, layer = make_layer(tmp_path)
    task = ledger.submit("nova", "Research a bounded opportunity", required_evidence=["source"])
    layer.run_ai(
        task.task_id,
        provider=lambda worker, profile, prompt: {"summary": "Candidate prepared"},
    )
    evidence = {"source": "https://example.org/official"}
    secret = "separate-trusted-auditor-signing-secret-32-bytes"

    monkeypatch.delenv("ULTRON_AUDITOR_HMAC_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="auditor signing secret"):
        ledger.verify(
            task.task_id, "auditor", evidence,
            signature=auditor_signature(task.task_id, evidence, secret),
        )

    monkeypatch.setenv("ULTRON_AUDITOR_HMAC_SECRET", secret)
    altered_evidence = {"source": "https://example.org/altered"}
    with pytest.raises(PermissionError, match="signature is invalid"):
        ledger.verify(
            task.task_id, "auditor", altered_evidence,
            signature=auditor_signature(task.task_id, evidence, secret),
        )

    verified = ledger.verify(
        task.task_id, "auditor", evidence,
        signature=auditor_signature(task.task_id, evidence, secret),
    )
    assert verified.status == "VERIFIED"


def test_retries_are_bounded_backed_off_and_audited(tmp_path, monkeypatch):
    from ultron import execution

    clock = [1_000.0]
    monkeypatch.setattr(execution.time, "time", lambda: clock[0])
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("forge", "Run a safe code check", max_attempts=2)
    first = ledger.claim(task.task_id, "OPERATIONS")
    failed = ledger.fail(task.task_id, "OPERATIONS", "synthetic failure", lease_token=first.lease_token)
    assert first.attempts == 1
    assert failed.status == "FAILED"
    assert ledger.next_ready_task("OPERATIONS") is None
    with pytest.raises(RuntimeError, match="backoff"):
        ledger.claim(task.task_id, "OPERATIONS")

    clock[0] += 30
    second = ledger.claim(task.task_id, "OPERATIONS")
    assert second.attempts == 2
    ledger.fail(task.task_id, "OPERATIONS", "second synthetic failure", lease_token=second.lease_token)
    with pytest.raises(RuntimeError, match="exhausted"):
        ledger.claim(task.task_id, "OPERATIONS")
    assert len(ledger.events(task.task_id)) == 5


def test_only_running_task_can_record_output(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("sales", "Draft a response")
    with pytest.raises(RuntimeError, match="running task"):
        ledger.record_output(task.task_id, "REVENUE", {"draft": "Not sent"}, lease_token="stale-token")

from concurrent.futures import ThreadPoolExecutor


def test_only_one_concurrent_output_transition_can_win(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("sales", "Draft a response")
    claimed = ledger.claim(task.task_id, "REVENUE")

    def record():
        try:
            ledger.record_output(task.task_id, "REVENUE", {"draft": "candidate"}, lease_token=claimed.lease_token)
            return "recorded"
        except RuntimeError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: record(), range(2)))

    assert sorted(outcomes) == ["recorded", "rejected"]
    assert ledger.get(task.task_id).status == "NOT_VERIFIED"
    assert len([
        event for event in ledger.events(task.task_id)
        if event["event"] == "task.output_recorded"
    ]) == 1


def test_failure_and_output_race_has_one_atomic_winner(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("sales", "Draft a response")
    claimed = ledger.claim(task.task_id, "REVENUE")

    def record():
        try:
            ledger.record_output(task.task_id, "REVENUE", {"draft": "candidate"}, lease_token=claimed.lease_token)
            return "recorded"
        except RuntimeError:
            return "rejected"

    def fail():
        try:
            ledger.fail(task.task_id, "REVENUE", "synthetic failure", lease_token=claimed.lease_token)
            return "failed"
        except RuntimeError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = [pool.submit(record), pool.submit(fail)]
        results = [future.result() for future in outcomes]

    assert results.count("rejected") == 1
    assert sorted(results) in (["failed", "rejected"], ["recorded", "rejected"])
    assert ledger.get(task.task_id).status in {"FAILED", "NOT_VERIFIED"}


def test_expired_worker_lease_is_recovered_and_retried_after_backoff(tmp_path, monkeypatch):
    from ultron import execution

    clock = [2_000.0]
    monkeypatch.setattr(execution.time, "time", lambda: clock[0])
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("nova", "Research a bounded opportunity")
    claimed = ledger.claim(task.task_id, "REVENUE")
    assert claimed.status == "RUNNING"

    clock[0] += 301
    assert ledger.recover_expired_leases("REVENUE") == 1
    recovered = ledger.get(task.task_id)
    assert recovered.status == "FAILED"
    assert ledger.next_ready_task("REVENUE") is None
    assert [event["event"] for event in ledger.events(task.task_id)][-1] == "task.lease_expired"

    clock[0] += 30
    retry = ledger.next_ready_task("REVENUE")
    assert retry is not None
    assert retry.task_id == task.task_id
    assert ledger.claim(task.task_id, "REVENUE").attempts == 2



def test_expired_worker_cannot_write_or_fail_after_a_new_lease_is_claimed(tmp_path, monkeypatch):
    from ultron import execution

    clock = [4_000.0]
    monkeypatch.setattr(execution.time, "time", lambda: clock[0])
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("nova", "Research a bounded opportunity")
    first = ledger.claim(task.task_id, "REVENUE")

    clock[0] += 301
    assert ledger.recover_expired_leases("REVENUE") == 1
    clock[0] += 30
    second = ledger.claim(task.task_id, "REVENUE")

    assert second.attempts == 2
    assert first.lease_token
    assert second.lease_token
    assert first.lease_token != second.lease_token

    with pytest.raises(PermissionError, match="lease token"):
        ledger.record_output(
            task.task_id, "REVENUE", {"draft": "stale output"},
            lease_token=first.lease_token,
        )
    with pytest.raises(PermissionError, match="lease token"):
        ledger.fail(
            task.task_id, "REVENUE", "stale failure",
            lease_token=first.lease_token,
        )

    assert ledger.get(task.task_id).status == "RUNNING"
    accepted = ledger.record_output(
        task.task_id, "REVENUE", {"draft": "current output"},
        lease_token=second.lease_token,
    )
    assert accepted.status == "NOT_VERIFIED"
    assert accepted.lease_token is None


def test_unexpired_worker_lease_is_not_recovered(tmp_path, monkeypatch):
    from ultron import execution

    clock = [3_000.0]
    monkeypatch.setattr(execution.time, "time", lambda: clock[0])
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("nova", "Research a bounded opportunity")
    ledger.claim(task.task_id, "REVENUE")

    clock[0] += 299
    assert ledger.recover_expired_leases("REVENUE") == 0
    assert ledger.get(task.task_id).status == "RUNNING"


def _approval_signature(task_id, approver_id, approval_reference, secret):
    import hashlib
    import hmac

    message = f"{task_id}\\n{approver_id}\\n{approval_reference}".encode()
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def test_approval_held_pipeline_resumes_only_with_trusted_signed_receipt(tmp_path, monkeypatch):
    ledger, layer = make_layer(tmp_path)
    pipeline = ledger.create_pipeline(
        "approval-resume",
        "Verify an owner approval can safely resume a held stage",
        [
            {
                "department_id": "sales",
                "objective": "Prepare a draft that requires owner approval",
                "external_action": True,
                "required_evidence": ["draft"],
            },
            {
                "department_id": "forge",
                "objective": "Run the next internal validation stage",
            },
        ],
    )
    task_id = pipeline["current_task_id"]
    assert pipeline["status"] == "AWAITING_APPROVAL"
    assert ledger.get(task_id).status == "AWAITING_APPROVAL"

    monkeypatch.delenv("ULTRON_APPROVAL_HMAC_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        ledger.approve_task(
            task_id,
            approver_id="owner",
            approval_reference="approval-001",
            signature="0" * 64,
        )

    secret = "test-only-approval-secret-value-32-bytes"
    monkeypatch.setenv("ULTRON_APPROVAL_HMAC_SECRET", secret)
    with pytest.raises(PermissionError, match="signature is invalid"):
        ledger.approve_task(
            task_id,
            approver_id="owner",
            approval_reference="approval-001",
            signature="0" * 64,
        )

    signature = _approval_signature(task_id, "owner", "approval-001", secret)
    approved = ledger.approve_task(
        task_id,
        approver_id="owner",
        approval_reference="approval-001",
        signature=signature,
    )
    assert approved.status == "READY"
    assert ledger.get_pipeline(pipeline["pipeline_id"])["status"] == "RUNNING"

    result = layer.run_ai(
        task_id,
        provider=lambda worker, profile_id, prompt: {"summary": "Draft prepared"},
    )
    assert result.status == "NOT_VERIFIED"
    monkeypatch.setenv("ULTRON_AUDITOR_HMAC_SECRET", AUDITOR_SECRET)
    draft_evidence = {"draft": "draft evidence"}
    ledger.verify(
        task_id, "auditor", draft_evidence,
        signature=auditor_signature(task_id, draft_evidence),
    )
    advanced = ledger.get_pipeline(pipeline["pipeline_id"])
    assert advanced["current_stage_index"] == 1
    assert advanced["status"] == "RUNNING"
    assert ledger.get(advanced["current_task_id"]).status == "READY"


def test_failure_event_never_persists_raw_error_text(tmp_path):
    ledger, _ = make_layer(tmp_path)
    task = ledger.submit("forge", "Run a safe code check", max_attempts=2)
    claimed = ledger.claim(task.task_id, "OPERATIONS")
    diagnostic = "PRIVATE-DIAGNOSTIC-DO-NOT-PERSIST"
    ledger.fail(
        task.task_id, "OPERATIONS", diagnostic, lease_token=claimed.lease_token
    )

    failure_events = [
        event for event in ledger.events(task.task_id)
        if event["event"] == "task.failed"
    ]
    assert len(failure_events) == 1
    assert failure_events[0]["details"] == {
        "failure_code": "worker_execution_failed",
        "retryable": True,
        "retry_after_seconds": 30,
    }
    assert diagnostic not in str(ledger.events(task.task_id))
