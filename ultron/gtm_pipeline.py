"""Evidence-gated GTM opportunity and lead lifecycle.

This module is deterministic and side-effect free. It stores no contacts and
sends nothing; it records public-source research, approval evidence and
settled-revenue evidence supplied by an authorised operator.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from typing import Final
from urllib.parse import urlparse

import json
import os
import tempfile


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


def _validate_records(records: list[GTMRecord]) -> None:
    seen: set[str] = set()
    for record in records:
        if not isinstance(record, GTMRecord):
            raise TypeError("all pipeline entries must be GTMRecord values")
        if record.record_id in seen:
            raise ValueError(f"duplicate record_id: {record.record_id}")
        seen.add(record.record_id)
        if record.stage not in STAGES:
            raise ValueError(f"unknown GTM stage in record {record.record_id}")
        if type(record.settled_revenue_pence) is not int or record.settled_revenue_pence < 0:
            raise ValueError("settled revenue must be non-negative integer pence")
        if record.stage != "WON" and record.settled_revenue_pence != 0:
            raise ValueError("settled revenue can only be stored for WON records")


def save_records(records: list[GTMRecord], destination: str | Path) -> Path:
    """Atomically save a validated list of non-sensitive GTM records as JSON."""
    if not isinstance(records, list):
        raise TypeError("records must be a list")
    _validate_records(records)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(record) for record in records]
    temporary_name = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            json.dump(payload, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        os.replace(temporary_name, path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)
    return path


def load_records(source: str | Path) -> list[GTMRecord]:
    """Load and validate the JSON pipeline store; reject malformed or duplicate data."""
    path = Path(source)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("pipeline store must contain valid JSON") from exc
    if not isinstance(payload, list):
        raise TypeError("pipeline store must contain a JSON list")
    try:
        records = [GTMRecord(**item) for item in payload]
    except (TypeError, ValueError) as exc:
        raise ValueError("pipeline store contains an invalid record") from exc
    _validate_records(records)
    return records


def render_pipeline_report(records: list[GTMRecord]) -> str:
    """Render a privacy-minimised funnel summary with settled revenue kept distinct."""
    if not isinstance(records, list):
        raise TypeError("records must be a list")
    _validate_records(records)
    counts = {stage: sum(record.stage == stage for record in records) for stage in STAGES}
    settled = sum(record.settled_revenue_pence for record in records if record.stage == "WON")
    lines = [
        "# AIRWISE UK GTM Pipeline",
        "",
        f"Records: {len(records)}",
        f"Research: {counts['RESEARCH']}",
        f"Qualified: {counts['QUALIFIED']}",
        f"Offer drafted: {counts['OFFER_DRAFTED']}",
        f"Awaiting approval: {counts['AWAITING_APPROVAL']}",
        f"Approved to contact: {counts['APPROVED_TO_CONTACT']}",
        f"Contacted: {counts['CONTACTED']}",
        f"Won: {counts['WON']}",
        f"Lost: {counts['LOST']}",
        f"Settled revenue: £{settled / 100:.2f}",
        "",
        (
            "Research and pipeline stages are not revenue. Only evidenced settled receipts "
            "in WON records are included."
        ),
        "",
        "## Next actions",
        "",
    ]
    pending = [record for record in records if record.stage not in {"WON", "LOST"}]
    if not pending:
        lines.append("No active records.")
    for record in sorted(pending, key=lambda item: (item.stage, item.record_id)):
        lines.append(f"- {record.name} ({record.stage}): {record.next_action}")
    return "\n".join(lines) + "\n"
