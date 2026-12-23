"""Evidence-gated GTM opportunity and lead lifecycle.

This module is deterministic and side-effect free. It stores no contacts and
sends nothing; it records public-source research, approval evidence and
settled-revenue evidence supplied by an authorised operator.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from typing import Final
from urllib.parse import urlparse

STAGES: Final[frozenset[str]] = frozenset(
    {
        "RESEARCH",
        "QUALIFIED",
        "OFFER_DRAFTED",
        "AWAITING_APPROVAL",
        "APPROVED_TO_CONTACT",
        "CONTACTED",
        "WON",
        "LOST",
    }
)

_TRANSITIONS: Final[dict[str, frozenset[str]]] = {
    "RESEARCH": frozenset({"QUALIFIED", "LOST"}),
    "QUALIFIED": frozenset({"OFFER_DRAFTED", "LOST"}),
    "OFFER_DRAFTED": frozenset({"AWAITING_APPROVAL", "LOST"}),
    "AWAITING_APPROVAL": frozenset({"APPROVED_TO_CONTACT", "LOST"}),
    "APPROVED_TO_CONTACT": frozenset({"CONTACTED", "LOST"}),
    "CONTACTED": frozenset({"WON", "LOST"}),
    "WON": frozenset(),
    "LOST": frozenset(),
}


@dataclass(frozen=True)
class GTMRecord:
    """One source-traceable opportunity or prospect in the shared GTM funnel."""

    record_id: str
    name: str
    kind: str
    source_url: str
    source_checked: str
    evidence: str
    next_action: str
    stage: str = "RESEARCH"
    external_action_approved: bool = False
    approval_reference: str = ""
    contacted: bool = False
    settled_revenue_pence: int = 0
    outcome_evidence: str = ""


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def create_record(
    *,
    record_id: str,
    name: str,
    kind: str,
    source_url: str,
    source_checked: str,
    evidence: str,
    next_action: str,
) -> GTMRecord:
    """Create an uncontacted research record with a dated HTTPS source."""
    record_id = _required_text(record_id, "record_id")
    name = _required_text(name, "name")
    kind = _required_text(kind, "kind")
    source_url = _required_text(source_url, "source_url")
    evidence = _required_text(evidence, "evidence")
    next_action = _required_text(next_action, "next_action")
    parsed = urlparse(source_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("source_url must be an https source")
    try:
        date.fromisoformat(source_checked)
    except (TypeError, ValueError) as exc:
        raise ValueError("source_checked must be an ISO date (YYYY-MM-DD)") from exc
    return GTMRecord(
        record_id=record_id,
        name=name,
        kind=kind,
        source_url=source_url,
        source_checked=source_checked,
        evidence=evidence,
        next_action=next_action,
    )


def advance_record(
    record: GTMRecord,
    next_stage: str,
    *,
    evidence: str = "",
    approval_reference: str = "",
    settled_revenue_pence: int = 0,
) -> GTMRecord:
    """Advance one lifecycle step while enforcing approval and payment gates."""
    if not isinstance(record, GTMRecord):
        raise TypeError("record must be a GTMRecord")
    next_stage = _required_text(next_stage, "next_stage").upper()
    if next_stage not in STAGES:
        raise ValueError("unknown GTM stage")
    if next_stage not in _TRANSITIONS[record.stage]:
        if next_stage == "CONTACTED" and not record.external_action_approved:
            raise PermissionError("explicit approval is required before contact")
        raise ValueError(f"invalid GTM transition: {record.stage} -> {next_stage}")

    if next_stage == "APPROVED_TO_CONTACT":
        approval_reference = _required_text(approval_reference, "approval_reference")
    if next_stage == "CONTACTED":
        if not record.external_action_approved:
            raise PermissionError("explicit approval is required before contact")
        evidence = _required_text(evidence, "evidence")
    if next_stage == "WON":
        if type(settled_revenue_pence) is not int or settled_revenue_pence <= 0:
            raise ValueError("WON requires positive settled payment evidence")
        evidence = _required_text(evidence, "evidence")
    elif settled_revenue_pence != 0:
        raise ValueError("settled revenue can only be recorded at WON")

    return replace(
        record,
        stage=next_stage,
        external_action_approved=(
            True if next_stage == "APPROVED_TO_CONTACT" else record.external_action_approved
        ),
        approval_reference=(
            approval_reference if next_stage == "APPROVED_TO_CONTACT" else record.approval_reference
        ),
        contacted=True if next_stage == "CONTACTED" else record.contacted,
        settled_revenue_pence=(
            settled_revenue_pence if next_stage == "WON" else record.settled_revenue_pence
        ),
        outcome_evidence=evidence if evidence else record.outcome_evidence,
    )
