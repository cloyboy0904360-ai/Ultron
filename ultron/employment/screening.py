"""Deterministic, evidence-first screening for public remote-work opportunities."""
from __future__ import annotations

from dataclasses import dataclass

from ultron.employment.models import OpportunityRecord


@dataclass(frozen=True)
class ScreeningResult:
    status: str
    reasons: tuple[str, ...]
    risk_flags: tuple[str, ...]
    priority_score: int | None
    score_factors: tuple[str, ...]


_FEE_TERMS = ("application fee", "registration fee", "training fee", "pay to apply",
              "buy a kit", "purchase equipment", "deposit required", "pre-fund",
              "send money", "money transfer", "money forwarding")
_PROHIBITED_AI_TERMS = ("ai tools prohibited", "no ai assistance", "generative ai prohibited")
_SPECIALIST_CREDENTIAL_TERMS = (
    "general medical council", "gmc registration", "licence to practise",
    "license to practice", "nmc registration", "hcpc registration",
    "solicitor qualification", "chartered accountant",
)
_SUITABILITY_CONFIRMATION_FLAGS = frozenset({
    "DEVICE_OVERLAY_PERMISSION_TO_CONFIRM",
    "GAMING_INTEREST_NOT_CONFIRMED",
    "SCREEN_AUDIO_CONSENT_NOT_CONFIRMED",
})


def screen_opportunity(record: OpportunityRecord) -> ScreeningResult:
    risks = list(record.risk_flags)
    text = f"{record.description} {record.evidence_excerpt} {record.eligibility} {record.device_requirements} {record.payout_timing}".lower()

    if any(term in text for term in _FEE_TERMS):
        return ScreeningResult("REJECTED", ("UPFRONT_FEE_OR_MONEY_TRANSFER",),
                               tuple(sorted(set(risks + ["SCAM_INDICATOR"]))), None, ())
    if "uk" in record.eligibility.lower() and any(x in record.eligibility.lower()
            for x in ("not eligible", "cannot apply", "unavailable")):
        return ScreeningResult("REJECTED", ("UK_APPLICANTS_NOT_ELIGIBLE",),
                               tuple(sorted(set(risks))), None, ())
    if record.remote_status in {"onsite", "in-person", "in_person", "office-only"}:
        return ScreeningResult("REJECTED", ("NOT_REMOTE",), tuple(sorted(set(risks))), None, ())
    if any(term in text for term in _PROHIBITED_AI_TERMS):
        return ScreeningResult("REJECTED", ("AI_USE_EXPLICITLY_PROHIBITED",),
                               tuple(sorted(set(risks + ["AI_RESTRICTION"]))), None, ())

    unknown = []
    if record.verification_status != "VERIFIED":
        unknown.append("SOURCE_NOT_FULLY_VERIFIED")
    if _SUITABILITY_CONFIRMATION_FLAGS.intersection(risks):
        unknown.append("CANDIDATE_SUITABILITY_CONFIRMATION_REQUIRED")
    if any(term in text for term in _SPECIALIST_CREDENTIAL_TERMS):
        unknown.append("SPECIALIST_CREDENTIALS_NOT_CONFIRMED")
    if not any(term in record.eligibility.lower() for term in ("united kingdom", "uk applicants", "uk residents")):
        unknown.append("UK_ELIGIBILITY_UNCONFIRMED")
    if record.remote_status not in {"remote", "fully remote", "remote-only"}:
        unknown.append("REMOTE_STATUS_UNCONFIRMED")
    device = record.device_requirements.lower()
    device_unconfirmed = any(term in device for term in ("not stated", "unknown", "confirm before applying", "to confirm"))
    if device_unconfirmed or not any(term in device for term in ("phone", "smartphone", "mobile")):
        unknown.append("PHONE_COMPATIBILITY_UNCONFIRMED")
    if record.pay_min_minor is None and record.pay_max_minor is None:
        unknown.append("PAY_NOT_STATED")
    if record.payout_timing.lower() in {"unknown", "not stated", "unverified", "n/a"}:
        unknown.append("PAYOUT_TIMING_UNCONFIRMED")
    if unknown:
        return ScreeningResult("NOT_VERIFIED", tuple(unknown), tuple(sorted(set(risks))), None, ())

    factors = []
    score = 0
    if record.payout_timing.lower() in {"daily", "within 24 hours", "same day"}:
        score += 40
        factors.append("FAST_STATED_PAYOUT:+40")
    elif record.payout_timing.lower() in {"weekly", "within 7 days"}:
        score += 30
        factors.append("WEEKLY_STATED_PAYOUT:+30")
    else:
        score += 10
        factors.append("OTHER_STATED_PAYOUT:+10")
    if record.pay_min_minor is not None:
        score += min(30, record.pay_min_minor // 500)
        factors.append("PAY_MINIMUM_RECORDED")
    score += 20
    factors.append("UK_REMOTE_PHONE_COMPATIBLE:+20")
    return ScreeningResult("QUALIFIED", ("ALL_REQUIRED_EVIDENCE_PRESENT",),
                           tuple(sorted(set(risks))), score, tuple(factors))
