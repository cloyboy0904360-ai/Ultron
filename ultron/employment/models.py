"""Validated public opportunity metadata; never store applicant information here."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit


_ALLOWED_FIELDS = frozenset({
    "opportunity_id", "source_url", "captured_at", "platform", "employer", "title",
    "description", "eligibility", "remote_status", "device_requirements",
    "pay_currency", "pay_min_minor", "pay_max_minor", "pay_basis", "payout_timing",
    "deadline", "evidence_excerpt", "verification_status", "risk_flags",
})
_PRIVATE_KEY_FRAGMENTS = (
    "applicant", "national_insurance", "passport", "bank", "password", "email_address",
    "phone_number", "home_address", "date_of_birth",
)


@dataclass(frozen=True)
class OpportunityRecord:
    opportunity_id: str
    source_url: str
    captured_at: str
    platform: str
    employer: str
    title: str
    description: str
    eligibility: str
    remote_status: str
    device_requirements: str
    pay_currency: str
    pay_min_minor: int | None
    pay_max_minor: int | None
    pay_basis: str
    payout_timing: str
    deadline: str
    evidence_excerpt: str
    verification_status: str
    risk_flags: tuple[str, ...]


def validate_opportunity_record(data: dict) -> OpportunityRecord:
    if not isinstance(data, dict):
        raise TypeError("opportunity record must be an object")
    for key in data:
        lowered = str(key).lower()
        if any(fragment in lowered for fragment in _PRIVATE_KEY_FRAGMENTS):
            raise ValueError(f"private applicant field is not permitted: {key}")
    unknown = set(data) - _ALLOWED_FIELDS
    if unknown:
        raise ValueError(f"unknown opportunity fields: {sorted(unknown)}")
    missing = _ALLOWED_FIELDS - set(data)
    if missing:
        raise ValueError(f"missing opportunity fields: {sorted(missing)}")

    def required_text(key: str) -> str:
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
        return value.strip()

    opportunity_id = required_text("opportunity_id")
    if opportunity_id != opportunity_id.strip() or len(opportunity_id) > 160:
        raise ValueError("opportunity_id must be a stable non-empty identifier")

    source_url = required_text("source_url")
    parsed = urlsplit(source_url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("source_url must be a safe HTTPS URL without credentials")
    if parsed.query or parsed.fragment:
        raise ValueError("source_url must not contain query parameters or fragments")

    captured_at = required_text("captured_at")
    try:
        timestamp = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("captured_at must be an ISO-8601 timestamp") from exc
    if timestamp.tzinfo is None:
        raise ValueError("captured_at must include a timezone")

    currency = required_text("pay_currency")
    if currency not in {"GBP", "EUR", "USD"}:
        raise ValueError("pay_currency must be an explicitly supported ISO currency")

    def amount(key: str) -> int | None:
        value = data[key]
        if value is None:
            return None
        if type(value) is not int or value < 0:
            raise ValueError(f"{key} must be a non-negative integer minor-unit amount or null")
        return value

    pay_min = amount("pay_min_minor")
    pay_max = amount("pay_max_minor")
    if pay_min is not None and pay_max is not None and pay_min > pay_max:
        raise ValueError("pay_min_minor cannot exceed pay_max_minor")

    verification = required_text("verification_status")
    if verification not in {"VERIFIED", "PARTIAL", "NOT_VERIFIED"}:
        raise ValueError("verification_status must be VERIFIED, PARTIAL or NOT_VERIFIED")
    payout = required_text("payout_timing")
    if verification == "VERIFIED" and payout.lower() in {"unknown", "not stated", "unverified", "n/a"}:
        raise ValueError("payout evidence is required for VERIFIED records")

    risks = data["risk_flags"]
    if not isinstance(risks, list) or any(not isinstance(item, str) or not item.strip() for item in risks):
        raise ValueError("risk_flags must be a list of non-empty strings")

    return OpportunityRecord(
        opportunity_id=opportunity_id, source_url=source_url, captured_at=captured_at,
        platform=required_text("platform"), employer=required_text("employer"),
        title=required_text("title"), description=required_text("description"),
        eligibility=required_text("eligibility"), remote_status=required_text("remote_status").lower(),
        device_requirements=required_text("device_requirements"), pay_currency=currency,
        pay_min_minor=pay_min, pay_max_minor=pay_max, pay_basis=required_text("pay_basis"),
        payout_timing=payout, deadline=required_text("deadline"),
        evidence_excerpt=required_text("evidence_excerpt"), verification_status=verification,
        risk_flags=tuple(item.strip() for item in risks),
    )
