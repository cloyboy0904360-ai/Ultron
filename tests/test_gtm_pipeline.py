import pytest

from ultron.gtm_pipeline import advance_record, create_record


def test_create_record_requires_traceable_source_and_starts_uncontacted():
    record = create_record(
        record_id="lead-001",
        name="Example Plumbing",
        kind="prospect",
        source_url="https://example.com/contact",
        source_checked="2026-12-23",
        evidence="Public business contact page",
        next_action="Verify service fit",
    )
    assert record.stage == "RESEARCH"
    assert record.contacted is False
    assert record.external_action_approved is False
    assert record.settled_revenue_pence == 0


def test_rejects_untraceable_or_non_https_source():
    with pytest.raises(ValueError, match="https source"):
        create_record(
            record_id="lead-002",
            name="Example",
            kind="prospect",
            source_url="http://example.com",
            source_checked="2026-12-23",
            evidence="Public page",
            next_action="Review",
        )


def test_contact_stage_requires_explicit_approval():
    record = create_record(
        record_id="lead-003",
        name="Example",
        kind="prospect",
        source_url="https://example.com",
        source_checked="2026-12-23",
        evidence="Public page",
        next_action="Review",
    )
    with pytest.raises(PermissionError, match="approval"):
        advance_record(record, "CONTACTED")


def _contacted_record(record_id="lead-004"):
    record = create_record(
        record_id=record_id,
        name="Example",
        kind="service",
        source_url="https://example.com",
        source_checked="2026-12-23",
        evidence="Buyer discovery notes",
        next_action="Prepare offer",
    )
    for stage in ("QUALIFIED", "OFFER_DRAFTED", "AWAITING_APPROVAL"):
        record = advance_record(record, stage)
    record = advance_record(record, "APPROVED_TO_CONTACT", approval_reference="approval-123")
    return advance_record(record, "CONTACTED", evidence="Contact sent by owner")


def test_customer_win_requires_settled_revenue_evidence():
    with pytest.raises(ValueError, match="settled payment"):
        advance_record(_contacted_record(), "WON")


def test_approved_contact_and_won_require_evidence():
    record = create_record(
        record_id="lead-005",
        name="Example",
        kind="prospect",
        source_url="https://example.com",
        source_checked="2026-12-23",
        evidence="Public page",
        next_action="Review",
    )
    for stage in ("QUALIFIED", "OFFER_DRAFTED", "AWAITING_APPROVAL"):
        record = advance_record(record, stage)
    approved = advance_record(record, "APPROVED_TO_CONTACT", approval_reference="approval-123")
    contacted = advance_record(approved, "CONTACTED", evidence="Contact sent by owner")
    won = advance_record(
        contacted,
        "WON",
        evidence="Provider settlement reference PAY-123",
        settled_revenue_pence=12500,
    )
    assert contacted.contacted is True
    assert won.stage == "WON"
    assert won.settled_revenue_pence == 12500


def test_pipeline_records_round_trip_without_losing_evidence(tmp_path):
    from ultron.gtm_pipeline import load_records, save_records

    record = _contacted_record("lead-roundtrip")
    saved = save_records([record], tmp_path / "nested" / "records.json")
    loaded = load_records(saved)
    assert loaded == [record]


def test_pipeline_store_rejects_duplicate_record_ids(tmp_path):
    from ultron.gtm_pipeline import save_records

    record = _contacted_record("duplicate")
    with pytest.raises(ValueError, match="duplicate record_id"):
        save_records([record, record], tmp_path / "records.json")


def test_pipeline_report_separates_settled_revenue_from_research(tmp_path):
    from ultron.gtm_pipeline import render_pipeline_report

    research = create_record(
        record_id="report-research",
        name="Uncontacted prospect",
        kind="prospect",
        source_url="https://example.com",
        source_checked="2026-12-23",
        evidence="Public page",
        next_action="Qualify",
    )
    won = advance_record(
        _contacted_record("report-won"),
        "WON",
        evidence="Settlement reference PAY-456",
        settled_revenue_pence=9000,
    )
    report = render_pipeline_report([research, won])
    assert "Research: 1" in report
    assert "Won: 1" in report
    assert "Settled revenue: £90.00" in report
    assert "Uncontacted prospect" in report
