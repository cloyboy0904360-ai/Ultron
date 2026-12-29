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



def test_ai_horde_anonymous_provider_is_explicit_and_needs_no_secret(monkeypatch):
    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("FREE_LLM_API_KEY", raising=False)
    from ultron.llm_client import load_llm_config

    config = load_llm_config()
    assert config.provider == "ai-horde-anonymous"
    assert config.base_url == "https://oai.aihorde.net/v1"
    assert config.api_key == "0000000000"


def test_ai_horde_uses_only_online_preferred_model_and_512_token_ceiling(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    config = load_llm_config()
    catalogue = {"data": [
        {"id": "koboldcpp/Llama-3.2-3B-Instruct", "x_horde": {"workers": 2}},
        {"id": "koboldcpp/Qwen3-8B", "x_horde": {"workers": 0}},
    ]}
    completion = {"model": "koboldcpp/Llama-3.2-3B-Instruct",
                  "choices": [{"message": {"content":
                  '{"summary":"Draft reviewed","findings":[],"next_steps":[],"limitations":[]}'}}],
                  "x_horde": {"worker": "test-worker", "kudos": 0}}
    calls = []

    def fake_request(url, key, payload=None):
        calls.append((url, key, payload))
        return catalogue if payload is None else completion

    parsed, model, usage = request_completion_json(
        config, [{"role": "user", "content": "Review this script"}], fake_request
    )
    assert parsed["summary"] == "Draft reviewed"
    assert model == "koboldcpp/Llama-3.2-3B-Instruct"
    assert calls[0][0] == "https://oai.aihorde.net/v1/models"
    assert calls[0][1] == "0000000000"
    assert calls[1][2]["max_tokens"] == 512
    assert calls[1][2]["model"] == "koboldcpp/Llama-3.2-3B-Instruct"
    assert usage["x_horde"]["kudos"] == 0


def test_ai_horde_refuses_when_no_preferred_model_has_online_workers(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    config = load_llm_config()
    catalogue = {"data": [
        {"id": "koboldcpp/Llama-3.2-3B-Instruct", "x_horde": {"workers": 0}},
        {"id": "other/model", "x_horde": {"workers": 5}},
    ]}
    with pytest.raises(RuntimeError, match="no preferred free model"):
        request_completion_json(
            config, [{"role": "user", "content": "test"}],
            lambda url, key, payload=None: catalogue,
        )
