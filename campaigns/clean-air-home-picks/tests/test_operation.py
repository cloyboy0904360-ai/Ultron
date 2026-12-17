import json

import pytest

from operation import AffiliateLedger, Event, approval_status


def test_counts_only_paid_commission_as_cash():
    ledger = AffiliateLedger([
        Event.create("order_attributed"),
        Event.create("commission_pending", amount_pence=400),
        Event.create("commission_approved", amount_pence=400),
    ])
    result = ledger.summary()
    assert result["attributed_orders"] == 1
    assert result["cash_received_gbp"] == "0.00"
    assert result["pending_commission_pence"] == 400
    assert result["approved_commission_pence"] == 400


def test_paid_commission_counts_as_cash():
    ledger = AffiliateLedger([Event.create("commission_paid", amount_pence=400)])
    assert ledger.summary()["cash_received_gbp"] == "4.00"


def test_rejects_unknown_event():
    with pytest.raises(ValueError):
        Event.create("publish_post")


def test_approval_controls_are_locked():
    controls = approval_status()
    assert controls["publishing"] == "BLOCKED_WITHOUT_EXPLICIT_APPROVAL"
    assert controls["spending"] == "BLOCKED_WITHOUT_EXPLICIT_APPROVAL"


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "ledger.json"
    AffiliateLedger([Event.create("link_click")]).save(path)
    restored = AffiliateLedger.load(path)
    assert restored.summary()["clicks"] == 1
    assert json.loads(path.read_text())
