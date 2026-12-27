import json
from unittest.mock import patch

from ultron.multi_provider_adapter import run_provider_analysis


def test_multi_provider_adapter_uses_only_configured_provider_and_model(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "true")
    response = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "summary": "Research summary",
                    "findings": ["Evidence checked"],
                    "next_steps": ["Review source"],
                    "limitations": ["Provider limits can change"],
                })
            }
        }],
        "usage": {"total_tokens": 20},
    }

    with patch("ultron.multi_provider_adapter._post_chat_completion", return_value=response) as send:
        result = run_provider_analysis(
            "REVENUE", "nova", "Research a public market opportunity"
        )

    assert result["provider"] == "groq"
    assert result["model"] == "openai/gpt-oss-20b"
    assert result["status"] == "NOT_VERIFIED"
    assert result["external_actions_performed"] is False
    assert send.call_args.args[0]["base_url"] == "https://api.groq.com/openai/v1"
    assert send.call_args.args[1]["model"] == "openai/gpt-oss-20b"
    system_prompt = send.call_args.args[1]["messages"][0]["content"]
    assert "ULTRON CORE OPERATING PROTOCOL" in system_prompt
    assert "ONE REVENUE OPPORTUNITY" in system_prompt


def test_multi_provider_adapter_rejects_missing_cost_confirmation_before_request(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.delenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", raising=False)

    with patch("ultron.multi_provider_adapter._post_chat_completion") as send:
        try:
            run_provider_analysis("REVENUE", "nova", "Research a public market opportunity")
        except PermissionError as exc:
            assert "zero-cost" in str(exc)
        else:
            raise AssertionError("unverified provider should be blocked")

    send.assert_not_called()


def test_multi_provider_adapter_rejects_profile_outside_agent_scope_before_request(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "true")

    with patch("ultron.multi_provider_adapter._post_chat_completion") as send:
        try:
            run_provider_analysis("FINANCE_CONTROL", "nova", "Review a hypothetical budget")
        except PermissionError as exc:
            assert "not authorised" in str(exc)
        else:
            raise AssertionError("cross-agent profile use should be blocked")

    send.assert_not_called()
