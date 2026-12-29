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
    assert config.base_url == "https://aihorde.net/api"
    assert config.api_key == "0000000000"


def test_ai_horde_dry_runs_zero_cost_before_submitting_and_polls(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    config = load_llm_config()
    catalogue = [
        {"name": "koboldcpp/Llama-3.2-3B-Instruct", "count": 2, "queued": 0},
        {"name": "koboldcpp/Qwen3-8B", "count": 0, "queued": 0},
    ]
    status = {
        "done": True, "faulted": False, "kudos": 0,
        "generations": [{
            "state": "ok", "text":
            '{"summary":"Draft reviewed","findings":[],"next_steps":[],"limitations":[]}',
            "model": "koboldcpp/Llama-3.2-3B-Instruct", "worker_name": "test-worker",
        }],
    }
    calls = []

    def fake_request(url, key, payload=None):
        calls.append((url, key, payload))
        if url.endswith("/v2/status/models?type=text"):
            return catalogue
        if payload and payload.get("dry_run"):
            return {"kudos": 0, "resolved": {"models": ["koboldcpp/Llama-3.2-3B-Instruct"]}}
        if payload:
            return {"id": "request-123", "kudos": 0}
        return status

    parsed, model, usage = request_completion_json(
        config, [{"role": "user", "content": "Review this script"}], fake_request
    )
    assert parsed["summary"] == "Draft reviewed"
    assert model == "koboldcpp/Llama-3.2-3B-Instruct"
    assert calls[0][0].endswith("/v2/status/models?type=text")
    assert calls[1][2]["dry_run"] is True
    assert calls[1][2]["params"]["max_length"] == 256
    assert calls[2][2].get("dry_run") is None
    assert calls[2][2]["allow_downgrade"] is False
    assert calls[3][0].endswith("/v2/generate/text/status/request-123")
    assert usage["quoted_kudos"] == 0
    assert usage["actual_kudos"] == 0


def test_ai_horde_never_submits_when_dry_run_is_not_free(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    config = load_llm_config()
    calls = []

    def fake_request(url, key, payload=None):
        calls.append((url, key, payload))
        if url.endswith("/v2/status/models?type=text"):
            return [{"name": "koboldcpp/Llama-3.2-3B-Instruct", "count": 1}]
        return {"kudos": 1}

    with pytest.raises(RuntimeError, match="not free"):
        request_completion_json(config, [{"role": "user", "content": "test"}], fake_request)
    assert len(calls) == 2
    assert calls[1][2]["dry_run"] is True


def test_ai_horde_refuses_when_no_preferred_model_has_online_workers(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "ai-horde-anonymous")
    config = load_llm_config()
    catalogue = [
        {"name": "koboldcpp/Llama-3.2-3B-Instruct", "count": 0},
        {"name": "other/model", "count": 5},
    ]
    with pytest.raises(RuntimeError, match="no preferred free text model"):
        request_completion_json(
            config, [{"role": "user", "content": "test"}],
            lambda url, key, payload=None: catalogue,
        )


def test_local_ollama_provider_is_loopback_only_and_needs_no_secret(monkeypatch):
    from ultron.llm_client import load_llm_config

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "local-ollama")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("FREE_LLM_API_KEY", raising=False)
    config = load_llm_config()
    assert config.provider == "local-ollama"
    assert config.base_url == "http://127.0.0.1:11434/v1"
    assert config.model == "qwen2.5:1.5b"


def test_local_ollama_requires_installed_model_and_requests_json(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "local-ollama")
    config = load_llm_config()
    calls = []

    def fake_request(url, key, payload=None):
        calls.append((url, key, payload))
        if url.endswith("/models"):
            return {"data": [{"id": "qwen2.5:1.5b"}]}
        return {
            "model": "qwen2.5:1.5b",
            "choices": [{"message": {"content":
                '{"summary":"Locally reviewed","findings":[],"next_steps":[],"limitations":[]}'}}],
            "usage": {"total_tokens": 120},
        }

    parsed, model, usage = request_completion_json(
        config, [{"role": "user", "content": "Review AIRWISE script"}], fake_request
    )
    assert parsed["summary"] == "Locally reviewed"
    assert model == "qwen2.5:1.5b"
    assert calls[0][0] == "http://127.0.0.1:11434/v1/models"
    assert calls[1][2]["response_format"] == {"type": "json_object"}
    assert usage["total_tokens"] == 120


def test_local_ollama_fails_closed_if_model_is_missing(monkeypatch):
    from ultron.llm_client import load_llm_config, request_completion_json

    monkeypatch.setenv("ULTRON_LLM_PROVIDER", "local-ollama")
    config = load_llm_config()
    with pytest.raises(RuntimeError, match="no external provider fallback"):
        request_completion_json(
            config, [{"role": "user", "content": "test"}],
            lambda url, key, payload=None: {"data": []},
        )
