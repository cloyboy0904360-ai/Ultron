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


def test_run_analysis_checks_zero_pricing_before_inference(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "provider/model:free")
    catalogue = {"data": [
        {"id": "provider/model:free", "pricing": {"prompt": "0", "completion": "0"}}
    ]}
    completion = {"choices": [{"message": {"content": (
        '{"summary":"Summary","findings":[],"next_steps":[],"limitations":[]}'
    )}}]}
    with patch("ultron.ai_adapter._request_json", side_effect=[catalogue, completion]) as request:
        result = run_analysis("FINANCE_CONTROL", "finance", "Calculate a hypothetical margin")

    assert result["status"] == "NOT_VERIFIED"
    assert result["model"] == "provider/model:free"
    assert request.call_count == 2
    assert request.call_args_list[1].args[0].endswith("/chat/completions")
    assert "response_format" not in request.call_args_list[1].args[2]


def test_run_analysis_never_calls_inference_when_pricing_is_not_zero(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "provider/model:free")
    catalogue = {"data": [
        {"id": "provider/model:free", "pricing": {"prompt": "0.01", "completion": "0"}}
    ]}
    with patch("ultron.ai_adapter._request_json", return_value=catalogue) as request, pytest.raises(
        ValueError, match="price is not zero"
    ):
        run_analysis("FINANCE_CONTROL", "finance", "Calculate a hypothetical margin")

    assert request.call_count == 1


def test_run_analysis_rejects_direct_personal_contact_data(monkeypatch):
    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    with pytest.raises(ValueError, match="personal contact data"):
        run_analysis("REVENUE", "nova", "Contact brian@example.com for details")


def test_load_skill_reads_only_allowlisted_skill_from_skills_root(tmp_path, monkeypatch):
    from ultron import ai_adapter

    skill = tmp_path / "lead-research-assistant" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("Approved skill instructions", encoding="utf-8")
    monkeypatch.setattr(ai_adapter, "SKILLS_ROOT", tmp_path)

    assert ai_adapter.load_skill("lead-research-assistant") == "Approved skill instructions"


def test_load_skill_rejects_unknown_and_path_traversal_ids():
    from ultron.ai_adapter import load_skill

    for skill_id in ("unknown", "../secrets", "../../config/agents/profiles.json"):
        with pytest.raises(ValueError, match="not allowlisted"):
            load_skill(skill_id)


def test_load_skill_rejects_oversized_skill(tmp_path, monkeypatch):
    from ultron import ai_adapter

    skill = tmp_path / "lead-research-assistant" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("x" * (ai_adapter.MAX_SKILL_CHARS + 1), encoding="utf-8")
    monkeypatch.setattr(ai_adapter, "SKILLS_ROOT", tmp_path)

    with pytest.raises(ValueError, match="size limit"):
        ai_adapter.load_skill("lead-research-assistant")


def test_run_analysis_injects_authorised_skill_into_system_prompt(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "provider/model:free")
    catalogue = {"data": [
        {"id": "provider/model:free", "pricing": {"prompt": "0", "completion": "0"}}
    ]}
    completion = {"choices": [{"message": {"content": (
        '{"summary":"Summary","findings":[],"next_steps":[],"limitations":[]}'
    )}}]}
    with patch("ultron.ai_adapter.load_skill", return_value="Use evidence, draft only.") as loader, patch(
        "ultron.ai_adapter._request_json", side_effect=[catalogue, completion]
    ) as request:
        result = run_analysis(
            "REVENUE", "nova", "Research a legitimate UK opportunity",
            skill_id="lead-research-assistant",
        )

    loader.assert_called_once_with("lead-research-assistant")
    system_prompt = request.call_args_list[1].args[2]["messages"][0]["content"]
    assert "Use evidence, draft only." in system_prompt
    assert result["external_actions_performed"] is False


def test_run_analysis_rejects_skill_outside_agent_scope_before_network(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    with patch("ultron.ai_adapter._request_json") as request, pytest.raises(
        PermissionError, match="not authorised"
    ):
        run_analysis(
            "FINANCE_CONTROL", "finance", "Review a hypothetical budget",
            skill_id="lead-research-assistant",
        )

    request.assert_not_called()



def test_run_analysis_uses_free_llm_router_without_openrouter_catalogue(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("ULTRON_OPENROUTER_FREE_MODELS", raising=False)
    ready = {"data": [{"id": "groq-cloud/openai/gpt-oss-120b"}]}
    completion = {
        "model": "groq-cloud/openai/gpt-oss-120b",
        "choices": [{"message": {"content": (
            '{"summary":"Router summary","findings":[],"next_steps":[],"limitations":[]}'
        )}}],
        "usage": {"total_tokens": 17},
    }

    with patch(
        "ultron.ai_adapter._request_json", side_effect=[ready, completion]
    ) as request:
        result = run_analysis("FINANCE_CONTROL", "finance", "Summarise a hypothetical budget")

    assert result["provider"] == "free-llm-router"
    assert result["model"] == "groq-cloud/openai/gpt-oss-120b"
    assert result["provider_usage"] == {"total_tokens": 17}
    assert request.call_count == 2
    assert request.call_args_list[0].args[0] == (
        "http://127.0.0.1:4000/v1/models?ready=1&all=1"
    )
    assert request.call_args_list[1].args[0] == (
        "http://127.0.0.1:4000/v1/chat/completions"
    )
    assert request.call_args_list[1].args[2]["model"] == "auto:smart"


def test_run_analysis_blocks_router_models_outside_no_card_allowlist(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud")
    ready = {"data": [{"id": "aion-labs/aion-3.0-mini"}]}

    with patch(
        "ultron.ai_adapter._request_json", return_value=ready
    ) as request, pytest.raises(RuntimeError, match="outside the no-card provider allowlist"):
        run_analysis("FINANCE_CONTROL", "finance", "Summarise a hypothetical budget")

    assert request.call_count == 1


def test_run_analysis_blocks_free_llm_router_when_no_ready_models(monkeypatch):
    from unittest.mock import patch

    from ultron.ai_adapter import run_analysis

    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud")

    with patch(
        "ultron.ai_adapter._request_json", return_value={"data": []}
    ) as request, pytest.raises(RuntimeError, match="no ready free models"):
        run_analysis("FINANCE_CONTROL", "finance", "Summarise a hypothetical budget")

    assert request.call_count == 1
