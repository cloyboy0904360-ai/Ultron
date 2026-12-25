import pytest

from ultron.llm_client import ProviderConfigurationError, load_llm_config


def test_default_provider_preserves_existing_openrouter_configuration(monkeypatch):
    monkeypatch.delenv("ULTRON_LLM_PROVIDER", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("ULTRON_OPENROUTER_FREE_MODELS", "provider/model:free")

    config = load_llm_config()

    assert config.provider == "openrouter"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert config.api_key == "test-openrouter-key"
    assert config.model == "provider/model:free"


def test_free_llm_router_uses_local_openai_compatible_endpoint(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud,openrouter")
    monkeypatch.delenv("ULTRON_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("ULTRON_LLM_MODEL", raising=False)

    config = load_llm_config()

    assert config.provider == "free-llm-router"
    assert config.base_url == "http://127.0.0.1:4000/v1"
    assert config.api_key == "fllm-local-test-key"
    assert config.model == "auto:smart"
    assert config.allowed_provider_slugs == frozenset({"groq-cloud", "openrouter"})


def test_free_llm_router_rejects_non_auto_model_to_prevent_paid_model_pinning(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_MODEL", "openrouter/some-paid-model")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud")

    with pytest.raises(ProviderConfigurationError, match="auto"):
        load_llm_config()


def test_free_llm_router_rejects_remote_plain_http_endpoint(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.setenv("ULTRON_LLM_BASE_URL", "http://192.168.1.20:4000/v1")
    monkeypatch.setenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "groq-cloud")

    with pytest.raises(ProviderConfigurationError, match="HTTPS"):
        load_llm_config()


def test_free_llm_router_requires_its_router_key(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.delenv("FREE_LLM_API_KEY", raising=False)
    monkeypatch.delenv("ULTRON_LLM_API_KEY", raising=False)

    with pytest.raises(ProviderConfigurationError, match="router key"):
        load_llm_config()


def test_unknown_provider_fails_closed_without_fallback(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "unlisted-provider")

    with pytest.raises(ProviderConfigurationError, match="not allowlisted"):
        load_llm_config()



def test_free_llm_router_requires_explicit_no_card_provider_allowlist(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "free-llm-router")
    monkeypatch.setenv("FREE_LLM_API_KEY", "fllm-local-test-key")
    monkeypatch.delenv("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", raising=False)

    with pytest.raises(ProviderConfigurationError, match="provider allowlist"):
        load_llm_config()
