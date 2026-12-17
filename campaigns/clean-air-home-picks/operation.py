"""Approval-safe, single-product TikTok affiliate operations ledger.

This module records manually verified events. It does not publish, spend, place
orders, access accounts, or call external services.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Iterable

ALLOWED_EVENTS = {
    "content_view", "link_click", "product_visit", "order_attributed",
    "commission_pending", "commission_approved", "commission_paid",
    "order_cancelled", "commission_reversed",
}


@dataclass(frozen=True)
class Event:
    event_type: str
    occurred_at: str
    quantity: int = 1
    amount_pence: int = 0
    evidence_ref: str = ""
    note: str = ""

    @classmethod
    def create(cls, event_type: str, *, quantity: int = 1,
               amount_pence: int = 0, evidence_ref: str = "", note: str = "") -> "Event":
        if event_type not in ALLOWED_EVENTS:
            raise ValueError(f"Unsupported event type: {event_type}")
        if quantity < 1 or amount_pence < 0:
            raise ValueError("quantity must be positive and amount_pence non-negative")
        return cls(event_type, datetime.now(timezone.utc).isoformat(), quantity,
                   amount_pence, evidence_ref, note)


class AffiliateLedger:
    def __init__(self, events: Iterable[Event] = ()):
        self.events = list(events)

    def record(self, event: Event) -> None:
        if event.event_type not in ALLOWED_EVENTS:
            raise ValueError("Unsupported event type")
        self.events.append(event)

    def summary(self) -> dict:
        totals = {name: 0 for name in ALLOWED_EVENTS}
        for event in self.events:
            totals[event.event_type] += event.quantity
        paid = sum(e.amount_pence for e in self.events if e.event_type == "commission_paid")
        approved = sum(e.amount_pence for e in self.events if e.event_type == "commission_approved")
        pending = sum(e.amount_pence for e in self.events if e.event_type == "commission_pending")
        return {
            "views": totals["content_view"],
            "clicks": totals["link_click"],
            "product_visits": totals["product_visit"],
            "attributed_orders": totals["order_attributed"],
            "pending_commission_pence": pending,
            "approved_commission_pence": approved,
            "commission_paid_pence": paid,
            "cash_received_gbp": f"{paid / 100:.2f}",
            "note": "Only commission_paid is counted as cash received; platform-reported figures require evidence.",
        }

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps([asdict(e) for e in self.events], indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "AffiliateLedger":
        source = Path(path)
        if not source.exists():
            return cls()
        rows = json.loads(source.read_text(encoding="utf-8"))
        return cls(Event(**row) for row in rows)


def approval_status() -> dict:
    """Static safety declaration; no live execution capability is exposed."""
    return {
        "mode": "PREPARE_AND_MEASURE_ONLY",
        "publishing": "BLOCKED_WITHOUT_EXPLICIT_APPROVAL",
        "spending": "BLOCKED_WITHOUT_EXPLICIT_APPROVAL",
        "account_changes": "BLOCKED_WITHOUT_EXPLICIT_APPROVAL",
        "orders_and_refunds": "NOT_PERFORMED",
        "external_integrations": "NOT_CONFIGURED",
    }
