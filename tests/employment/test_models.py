from datetime import UTC, datetime

import pytest

from ultron.employment.models import validate_opportunity_record


def valid_record():
    return {
        "opportunity_id": "job-uk-001",
        "source_url": "https://careers.example.org/jobs/uk-001",
        "captured_at": "2026-12-27T14:00:00+00:00",
        "platform": "Employer careers",
        "employer": "Example Employer",
        "title": "Remote Content Reviewer",
        "description": "Review and classify written content.",
        "eligibility": "Applicants based in the United Kingdom",
        "remote_status": "remote",
        "device_requirements": "Smartphone and browser",
        "pay_currency": "GBP",
        "pay_min_minor": 1200,
        "pay_max_minor": 1800,
        "pay_basis": "hour",
        "payout_timing": "Weekly",
        "deadline": "2027-01-15",
        "evidence_excerpt": "Remote role; UK applicants may apply.",
        "verification_status": "VERIFIED",
        "risk_flags": [],
    }


def test_valid_public_opportunity_is_parsed_without_changing_source_facts():
    record = validate_opportunity_record(valid_record())

    assert record.opportunity_id == "job-uk-001"
    assert record.pay_currency == "GBP"
    assert record.pay_min_minor == 1200
    assert record.source_url == valid_record()["source_url"]


@pytest.mark.parametrize("field,value", [
    ("source_url", "javascript:alert(1)"),
    ("source_url", "not-a-url"),
    ("captured_at", "yesterday"),
    ("pay_currency", "POUNDS"),
    ("pay_min_minor", -1),
    ("pay_max_minor", "1800"),
    ("verification_status", "ASSUMED"),
])
def test_invalid_public_opportunity_fields_are_rejected(field, value):
    data = valid_record()
    data[field] = value

    with pytest.raises((TypeError, ValueError)):
        validate_opportunity_record(data)


def test_missing_payout_evidence_cannot_be_marked_verified():
    data = valid_record()
    data["payout_timing"] = ""
    data["verification_status"] = "VERIFIED"

    with pytest.raises(ValueError, match="payout"):
        validate_opportunity_record(data)


def test_private_applicant_fields_are_rejected_not_persisted():
    data = valid_record()
    data["national_insurance_number"] = "AB123456C"

    with pytest.raises(ValueError, match="private"):
        validate_opportunity_record(data)


def test_duplicate_identity_is_not_silently_normalised():
    data = valid_record()
    data["opportunity_id"] = " "

    with pytest.raises(ValueError, match="opportunity_id"):
        validate_opportunity_record(data)
