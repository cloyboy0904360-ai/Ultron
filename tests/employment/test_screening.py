from ultron.employment.models import validate_opportunity_record
from ultron.employment.screening import screen_opportunity


def record(**changes):
    data = {
        "opportunity_id": "job-uk-002",
        "source_url": "https://careers.example.org/jobs/uk-002",
        "captured_at": "2026-12-27T14:00:00+00:00",
        "platform": "Employer careers",
        "employer": "Example Employer",
        "title": "Remote Content Reviewer",
        "description": "Review content remotely.",
        "eligibility": "United Kingdom applicants may apply.",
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
    data.update(changes)
    return validate_opportunity_record(data)


def test_qualified_when_all_required_evidence_is_present():
    result = screen_opportunity(record())
    assert result.status == "QUALIFIED"
    assert result.priority_score is not None


def test_upfront_fee_is_rejected():
    result = screen_opportunity(record(description="Pay an application fee to apply."))
    assert result.status == "REJECTED"
    assert "UPFRONT_FEE_OR_MONEY_TRANSFER" in result.reasons


def test_in_person_role_is_rejected():
    result = screen_opportunity(record(remote_status="onsite"))
    assert result.status == "REJECTED"


def test_unknown_phone_compatibility_is_not_verified():
    result = screen_opportunity(record(device_requirements="Desktop browser required"))
    assert result.status == "NOT_VERIFIED"
    assert "PHONE_COMPATIBILITY_UNCONFIRMED" in result.reasons


def test_unknown_payout_is_not_qualified():
    result = screen_opportunity(record(payout_timing="Not stated", verification_status="PARTIAL"))
    assert result.status == "NOT_VERIFIED"
    assert "PAYOUT_TIMING_UNCONFIRMED" in result.reasons


def test_ai_prohibition_is_flagged_and_rejected():
    result = screen_opportunity(record(description="AI tools prohibited for this role."))
    assert result.status == "REJECTED"
    assert "AI_RESTRICTION" in result.risk_flags


def test_missing_uk_eligibility_is_not_qualified():
    result = screen_opportunity(record(eligibility="Applicants worldwide; location details not specified."))
    assert result.status == "NOT_VERIFIED"
    assert "UK_ELIGIBILITY_UNCONFIRMED" in result.reasons


def test_unresolved_candidate_suitability_flags_are_not_qualified():
    result = screen_opportunity(record(
        verification_status="VERIFIED",
        risk_flags=[
            "DEVICE_OVERLAY_PERMISSION_TO_CONFIRM",
            "GAMING_INTEREST_NOT_CONFIRMED",
            "SCREEN_AUDIO_CONSENT_NOT_CONFIRMED",
        ],
    ))
    assert result.status == "NOT_VERIFIED"
    assert "CANDIDATE_SUITABILITY_CONFIRMATION_REQUIRED" in result.reasons

def test_smartphone_compatibility_wording_does_not_pass_when_explicitly_unconfirmed():
    result = screen_opportunity(record(
        device_requirements="Smartphone compatibility not stated in the public advert; confirm before applying."
    ))
    assert result.status == "NOT_VERIFIED"
    assert "PHONE_COMPATIBILITY_UNCONFIRMED" in result.reasons



def test_regulated_professional_role_is_not_qualified_without_credential_confirmation():
    result = screen_opportunity(record(
        title="Remote ENT Consultant",
        description="Essential: full General Medical Council (GMC) registration with a licence to practise.",
    ))
    assert result.status == "NOT_VERIFIED"
    assert "SPECIALIST_CREDENTIALS_NOT_CONFIRMED" in result.reasons
