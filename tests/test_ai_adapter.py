import pytest

from ultron.ai_adapter import load_profile, validate_analysis_result
from ultron.model_policy import select_free_model


def test_select_free_model_requires_allowlisted_zero_price_model():
    catalogue = [
        {"id": "provider/model:free", "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "provider/model-paid", "pricing": {"prompt": "0.1", "completion": "0.2"}},
    ]
    assert select_free_model(catalogue, "provider/model:free") == "provider/model:free"


@pytest.mark.parametrize(
    "catalogue, allowlist",
    [
        ([{"id": "provider/model-paid", "pricing": {"prompt": "0", "completion": "0"}}], "provider/model-paid"),
        ([{"id": "provider/model:free", "pricing": {"prompt": "0.01", "completion": "0"}}], "provider/model:free"),
        ([{"id": "provider/model:free", "pricing": {"prompt": "0"}}], "provider/model:free"),
        ([{"id": "provider/model:free"}], "provider/model:free"),
        ([{"id": "provider/model:free", "pricing": {"prompt": "0", "completion": "0"}}], ""),
    ],
)
def test_select_free_model_fails_closed(catalogue, allowlist):
    with pytest.raises((ValueError, TypeError)):
        select_free_model(catalogue, allowlist)


def test_select_free_model_rejects_missing_catalogue_entry():
    with pytest.raises(ValueError, match="not available"):
        select_free_model([], "provider/model:free")


def test_validate_analysis_result_accepts_exact_schema():
    result = {
        "summary": "Evidence-based summary",
        "findings": ["Finding one"],
        "next_steps": ["Check source"],
        "limitations": ["No live verification"],
    }
    assert validate_analysis_result(result) == {
        **result, "status": "NOT_VERIFIED", "external_actions_performed": False
    }


def test_validate_analysis_result_rejects_extra_fields():
    with pytest.raises(ValueError, match="exactly"):
        validate_analysis_result({
            "summary": "x", "findings": [], "next_steps": [],
            "limitations": [], "action": "send_email",
        })


def test_validate_analysis_result_rejects_wrong_field_types():
    with pytest.raises(ValueError):
        validate_analysis_result({
            "summary": "x", "findings": "not a list",
            "next_steps": [], "limitations": [],
        })


@pytest.mark.parametrize("profile_id", ["nova", "forge", "sales", "ops", "finance", "pixel"])
def test_all_six_profiles_load(profile_id):
    profile = load_profile(profile_id)
    assert profile["id"] == profile_id
    assert profile["name"]


def test_unknown_profile_is_rejected():
    with pytest.raises(ValueError, match="unknown specialist profile"):
        load_profile("unknown")


def test_run_analysis_is_disabled_by_default(monkeypatch):
    from ultron.ai_adapter import run_analysis

    monkeypatch.delenv("ULTRON_AI_ENABLED", raising=False)
    with pytest.raises(RuntimeError, match="disabled"):
        run_analysis("REVENUE", "nova", "Research a legitimate UK opportunity")


def test_run_analysis_rejects_profile_outside_core_agent_scope(monkeypatch):
    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    with pytest.raises(PermissionError, match="not authorised"):
        run_analysis("FINANCE_CONTROL", "nova", "Research a legitimate UK opportunity")


def test_run_analysis_rejects_obvious_credentials_before_network(monkeypatch):
    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    with pytest.raises(ValueError, match="credential"):
        run_analysis("REVENUE", "nova", "My password=do-not-send-this")
