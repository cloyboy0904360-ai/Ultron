import pytest

from ultron.provider_registry import get_provider_config, list_supported_providers


def test_provider_directory_includes_openai_compatible_free_tier_candidates():
    providers = list_supported_providers()
    assert {"groq", "nvidia_nim", "ovhcloud", "chutes", "llm7"} <= set(providers)


def test_provider_selection_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ULTRON_AI_ENABLED", raising=False)
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    with pytest.raises(RuntimeError, match="AI is disabled"):
        get_provider_config()


def test_provider_requires_explicit_zero_cost_confirmation(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.delenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", raising=False)
    with pytest.raises(PermissionError, match="zero-cost"):
        get_provider_config()


def test_provider_config_uses_fixed_endpoint_and_explicit_model(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "true")
    config = get_provider_config()
    assert config == {
        "provider": "groq",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-20b",
        "api_key": "test-key",
    }


def test_provider_rejects_arbitrary_provider_and_missing_key(monkeypatch):
    monkeypatch.setenv("ULTRON_AI_ENABLED", "true")
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "unlisted")
    monkeypatch.setenv("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "true")
    with pytest.raises(ValueError, match="not allowlisted"):
        get_provider_config()
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "groq")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openai/gpt-oss-20b")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="API key"):
        get_provider_config()
