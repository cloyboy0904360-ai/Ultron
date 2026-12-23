import pytest

from ultron.finance_controls import (
    FinanceLedger,
    authorize_publication,
    record_cleared_receipt,
    record_spend,
)


def test_cleared_receipt_splits_exactly_fifty_fifty_and_is_audited():
    ledger = FinanceLedger()
    updated = record_cleared_receipt(
        ledger,
        receipt_id="receipt-001",
        amount_pence=10001,
        evidence_reference="bank-settlement-001",
        received_on="2026-12-23",
        cleared=True,
    )
    assert updated.reinvest_available_pence == 5000
    assert updated.retained_pence == 5001
    assert updated.audit[-1]["event"] == "receipt_allocated"


def test_pending_or_unverified_receipts_cannot_fund_spending():
    ledger = FinanceLedger()
    with pytest.raises(ValueError, match="cleared"):
        record_cleared_receipt(
            ledger,
            receipt_id="receipt-pending",
            amount_pence=10000,
            evidence_reference="pending-invoice",
            received_on="2026-12-23",
            cleared=False,
        )
    assert ledger.reinvest_available_pence == 0


def test_duplicate_receipt_cannot_be_counted_twice():
    ledger = FinanceLedger()
    args = {
        "receipt_id": "receipt-dup",
        "amount_pence": 10000,
        "evidence_reference": "settlement-dup",
        "received_on": "2026-12-23",
        "cleared": True,
    }
    ledger = record_cleared_receipt(ledger, **args)
    with pytest.raises(ValueError, match="duplicate"):
        record_cleared_receipt(ledger, **args)


def test_spend_cannot_exceed_reinvestment_balance_or_touch_retained_funds():
    ledger = record_cleared_receipt(
        FinanceLedger(),
        receipt_id="receipt-002",
        amount_pence=10000,
        evidence_reference="bank-002",
        received_on="2026-12-23",
        cleared=True,
    )
    with pytest.raises(PermissionError, match="available reinvestment"):
        record_spend(
            ledger,
            spend_id="spend-too-large",
            amount_pence=5001,
            purpose="approved campaign production",
            evidence_reference="supplier-invoice-1",
            spent_on="2026-12-23",
        )


def test_spend_rejects_personal_funds_borrowing_and_recurring_commitments():
    ledger = record_cleared_receipt(
        FinanceLedger(),
        receipt_id="receipt-003",
        amount_pence=20000,
        evidence_reference="bank-003",
        received_on="2026-12-23",
        cleared=True,
    )
    for kwargs in (
        {"funding_source": "personal"},
        {"funding_source": "borrowed"},
        {"recurring": True},
    ):
        with pytest.raises(PermissionError):
            record_spend(
                ledger,
                spend_id=f"blocked-{len(ledger.audit)}",
                amount_pence=100,
                purpose="routine campaign cost",
                evidence_reference="receipt",
                spent_on="2026-12-23",
                **kwargs,
            )


def test_publication_is_authorized_only_for_approved_channels_and_compliant_content():
    result = authorize_publication(
        channel="tiktok",
        content_id="shark-12s-001",
        compliant=True,
        affiliate=True,
        ad_disclosure=True,
        public_identity="AIRWISE UK",
        audit=[],
    )
    assert result[-1]["event"] == "publication_authorized"
    with pytest.raises(PermissionError):
        authorize_publication(
            channel="unapproved-channel",
            content_id="campaign-2",
            compliant=True,
            affiliate=False,
            ad_disclosure=False,
            public_identity="AIRWISE UK",
            audit=[],
        )
    with pytest.raises(PermissionError):
        authorize_publication(
            channel="youtube",
            content_id="affiliate-video",
            compliant=True,
            affiliate=True,
            ad_disclosure=False,
            public_identity="AIRWISE UK",
            audit=[],
        )


def test_spend_and_publication_audit_records_are_append_only():
    ledger = record_cleared_receipt(
        FinanceLedger(),
        receipt_id="receipt-004",
        amount_pence=10000,
        evidence_reference="bank-004",
        received_on="2026-12-23",
        cleared=True,
    )
    spent = record_spend(
        ledger,
        spend_id="spend-004",
        amount_pence=1000,
        purpose="one-off approved campaign asset",
        evidence_reference="receipt-004a",
        spent_on="2026-12-23",
    )
    assert spent.reinvest_available_pence == 4000
    assert spent.audit[-1]["event"] == "spend_recorded"
    assert len(spent.audit) == len(ledger.audit) + 1


def test_finance_ledger_persists_and_reconciles_balances_and_audit(tmp_path):
    from ultron.finance_controls import load_finance_ledger, save_finance_ledger

    ledger = record_cleared_receipt(
        FinanceLedger(),
        receipt_id="persist-001",
        amount_pence=10100,
        evidence_reference="settlement-101",
        received_on="2026-12-23",
        cleared=True,
    )
    ledger = record_spend(
        ledger,
        spend_id="persist-spend-001",
        amount_pence=500,
        purpose="one-off campaign asset",
        evidence_reference="expense-500",
        spent_on="2026-12-23",
    )
    path = save_finance_ledger(ledger, str(tmp_path / "finance" / "ledger.json"))
    assert load_finance_ledger(path) == ledger


def test_duplicate_spend_is_rejected_and_original_snapshot_is_unchanged():
    ledger = record_cleared_receipt(
        FinanceLedger(),
        receipt_id="spend-dup-receipt",
        amount_pence=10000,
        evidence_reference="settlement-dup-spend",
        received_on="2026-12-23",
        cleared=True,
    )
    kwargs = {
        "spend_id": "same-spend",
        "amount_pence": 100,
        "purpose": "one-off asset",
        "evidence_reference": "expense-ref",
        "spent_on": "2026-12-23",
    }
    spent = record_spend(ledger, **kwargs)
    with pytest.raises(ValueError, match="duplicate"):
        record_spend(spent, **kwargs)
    assert ledger.reinvest_available_pence == 5000
    assert len(ledger.spends) == 0
