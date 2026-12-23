"""Fail-closed finance and routine publishing authorisation controls.

This module records authorisations and ledger movements; it does not move money
or publish content. External execution remains the responsibility of a separately
connected, platform-compliant adapter.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Final


REINVESTMENT_BASIS_POINTS: Final[int] = 5_000
APPROVED_CHANNELS: Final[frozenset[str]] = frozenset(
    {"tiktok", "youtube", "instagram", "facebook", "google_business_profile"}
)
BLOCKED_FUNDING_SOURCES: Final[frozenset[str]] = frozenset(
    {"personal", "borrowed", "credit", "overdraft", "pending", "projected"}
)


@dataclass
class FinanceLedger:
    """In-memory ledger snapshot; callers must persist the returned snapshot."""

    receipts: list[dict[str, Any]] = field(default_factory=list)
    spends: list[dict[str, Any]] = field(default_factory=list)
    audit: list[dict[str, Any]] = field(default_factory=list)
    reinvest_available_pence: int = 0
    retained_pence: int = 0


def _positive_pence(value: int, field_name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field_name} must be a positive integer number of pence")
    return value


def _iso_date(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO date")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be an ISO date") from exc
    return value


def _audit(ledger: FinanceLedger, event: str, **details: Any) -> None:
    ledger.audit.append({"event": event, **details})


def record_cleared_receipt(
    ledger: FinanceLedger,
    *,
    receipt_id: str,
    amount_pence: int,
    evidence_reference: str,
    received_on: str,
    cleared: bool = True,
) -> FinanceLedger:
    """Allocate only evidenced, cleared receipts: 50% reinvestment, 50% retained.

    Odd pennies are rounded down for reinvestment; the retained allocation gets
    the remainder, ensuring the two allocations always equal the receipt.
    """
    if not isinstance(ledger, FinanceLedger):
        raise TypeError("ledger must be a FinanceLedger")
    if cleared is not True:
        raise ValueError("only cleared receipts can be allocated")
    receipt_id = str(receipt_id).strip()
    evidence_reference = str(evidence_reference).strip()
    if not receipt_id or not evidence_reference:
        raise ValueError("receipt_id and settlement evidence_reference are required")
    amount_pence = _positive_pence(amount_pence, "amount_pence")
    received_on = _iso_date(received_on, "received_on")
    if any(item["receipt_id"] == receipt_id for item in ledger.receipts):
        raise ValueError("duplicate receipt_id")
    reinvestment = amount_pence * REINVESTMENT_BASIS_POINTS // 10_000
    retained = amount_pence - reinvestment
    updated = deepcopy(ledger)
    updated.receipts.append(
        {
            "receipt_id": receipt_id,
            "amount_pence": amount_pence,
            "evidence_reference": evidence_reference,
            "received_on": received_on,
            "cleared": True,
            "reinvestment_pence": reinvestment,
            "retained_pence": retained,
        }
    )
    updated.reinvest_available_pence += reinvestment
    updated.retained_pence += retained
    _audit(
        updated,
        "receipt_allocated",
        receipt_id=receipt_id,
        amount_pence=amount_pence,
        reinvestment_pence=reinvestment,
        retained_pence=retained,
        evidence_reference=evidence_reference,
        received_on=received_on,
    )
    return updated


def record_spend(
    ledger: FinanceLedger,
    *,
    spend_id: str,
    amount_pence: int,
    purpose: str,
    evidence_reference: str,
    spent_on: str,
    funding_source: str = "business_reinvestment",
    recurring: bool = False,
) -> FinanceLedger:
    """Record a one-off spend only within the cleared reinvestment balance."""
    if not isinstance(ledger, FinanceLedger):
        raise TypeError("ledger must be a FinanceLedger")
    spend_id = str(spend_id).strip()
    purpose = str(purpose).strip()
    evidence_reference = str(evidence_reference).strip()
    if not spend_id or not purpose or not evidence_reference:
        raise ValueError("spend_id, purpose and evidence_reference are required")
    amount_pence = _positive_pence(amount_pence, "amount_pence")
    spent_on = _iso_date(spent_on, "spent_on")
    source = str(funding_source).strip().lower()
    if source in BLOCKED_FUNDING_SOURCES or source != "business_reinvestment":
        raise PermissionError("only cleared business reinvestment funds are permitted")
    if recurring is not False:
        raise PermissionError("recurring commitments require separate approval")
    if any(item["spend_id"] == spend_id for item in ledger.spends):
        raise ValueError("duplicate spend_id")
    if amount_pence > ledger.reinvest_available_pence:
        raise PermissionError("spend exceeds available reinvestment balance")
    updated = deepcopy(ledger)
    updated.spends.append(
        {
            "spend_id": spend_id,
            "amount_pence": amount_pence,
            "purpose": purpose,
            "evidence_reference": evidence_reference,
            "spent_on": spent_on,
            "funding_source": source,
            "recurring": False,
        }
    )
    updated.reinvest_available_pence -= amount_pence
    _audit(
        updated,
        "spend_recorded",
        spend_id=spend_id,
        amount_pence=amount_pence,
        purpose=purpose,
        evidence_reference=evidence_reference,
        spent_on=spent_on,
        remaining_reinvestment_pence=updated.reinvest_available_pence,
    )
    return updated


def authorize_publication(
    *,
    channel: str,
    content_id: str,
    compliant: bool,
    affiliate: bool,
    ad_disclosure: bool,
    public_identity: str,
    audit: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Authorize routine content for approved AIRWISE channels; never publish."""
    normalized_channel = str(channel).strip().lower()
    content_id = str(content_id).strip()
    if normalized_channel not in APPROVED_CHANNELS:
        raise PermissionError("channel is not on the approved AIRWISE UK channel list")
    if not content_id:
        raise ValueError("content_id is required for an auditable publication")
    if compliant is not True:
        raise PermissionError("content must pass platform, legal and brand compliance checks")
    if affiliate and ad_disclosure is not True:
        raise PermissionError("affiliate content requires a clear advertising disclosure")
    if str(public_identity).strip() != "AIRWISE UK":
        raise PermissionError("public identity must remain AIRWISE UK")
    if not isinstance(audit, list):
        raise TypeError("audit must be a list")
    updated_audit = deepcopy(audit)
    updated_audit.append(
        {
            "event": "publication_authorized",
            "channel": normalized_channel,
            "content_id": content_id,
            "public_identity": "AIRWISE UK",
            "affiliate": bool(affiliate),
            "ad_disclosure": bool(ad_disclosure),
            "compliance_checked": True,
            "external_execution": False,
        }
    )
    return updated_audit
