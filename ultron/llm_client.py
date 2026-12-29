"""Shared, fail-closed LLM provider adapter for ULTRON."""
from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from ultron.model_policy import select_free_model

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
AI_HORDE_BASE_URL = "https://aihorde.net/api"
AI_HORDE_ANONYMOUS_KEY = "0000000000"
AI_HORDE_PREFERRED_MODELS = ("koboldcpp/Llama-3.2-3B-Instruct", "koboldcpp/Qwen3-8B")
LOCAL_OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
LOCAL_OLLAMA_MODEL = "qwen2.5:1.5b"
FREE_LLM_LOCAL_BASE_URL = "http://127.0.0.1:4000/v1"
FREE_LLM_PROFILES = frozenset({
    "auto", "auto:fast", "auto:smart", "auto:coding",
    "auto:long", "auto:vision", "auto:reasoning", "auto:spread",
})


class ProviderConfigurationError(ValueError):
    """Raised when a provider is not explicitly configured within ULTRON policy."""


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    base_url: str
    api_key: str
    model: str
    model_allowlist: str = ""
    allowed_provider_slugs: frozenset[str] = frozenset()


def _router_base_url(value: str, environ: Mapping[str, str]) -> str:
    try:
        parsed = urlsplit(value.strip())
        _ = parsed.port
        hostname = (parsed.hostname or "").lower()
    except ValueError:
        raise ProviderConfigurationError("Free-LLM Router URL is invalid") from None
    if (
        parsed.scheme not in {"http", "https"}
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path.rstrip("/") != "/v1"
    ):
        raise ProviderConfigurationError("Free-LLM Router URL must be an HTTP(S) /v1 endpoint")
    is_loopback = hostname in {"localhost", "127.0.0.1", "::1"}
    if not is_loopback and parsed.scheme != "https":
        raise ProviderConfigurationError("remote Free-LLM Router endpoints must use HTTPS")
    if not is_loopback and environ.get("ULTRON_LLM_ALLOW_REMOTE_ROUTER", "").lower() != "true":
        raise ProviderConfigurationError("remote router requires explicit HTTPS opt-in")
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"


def load_llm_config(environ: Mapping[str, str] | None = None) -> LLMConfig:
    """Resolve one explicitly selected provider; never silently fall back."""
    values = os.environ if environ is None else environ
    provider = values.get("ULTRON_LLM_PROVIDER", "openrouter").strip().lower()

    if provider == "openrouter":
        api_key = values.get("OPENROUTER_API_KEY", "").strip()
        allowlist = values.get("ULTRON_OPENROUTER_FREE_MODELS", "").strip()
        if not api_key:
            raise ProviderConfigurationError("OPENROUTER_API_KEY is not configured")
        if not allowlist:
            raise ProviderConfigurationError("free model allowlist is not configured")
        model = allowlist.split(",", 1)[0].strip()
        return LLMConfig(
            provider="openrouter",
            base_url=OPENROUTER_BASE_URL,
            api_key=api_key,
            model=model,
            model_allowlist=allowlist,
        )

    if provider == "local-ollama":
        return LLMConfig(provider="local-ollama", base_url=LOCAL_OLLAMA_BASE_URL, api_key="ollama-local", model=LOCAL_OLLAMA_MODEL)

    if provider == "ai-horde-anonymous":
        return LLMConfig(provider="ai-horde-anonymous", base_url=AI_HORDE_BASE_URL, api_key=AI_HORDE_ANONYMOUS_KEY, model="auto:free")

    if provider == "free-llm-router":
        api_key = (
            values.get("ULTRON_LLM_API_KEY", "").strip()
            or values.get("FREE_LLM_API_KEY", "").strip()
        )
        if not api_key:
            raise ProviderConfigurationError("Free-LLM router key is not configured")
        model = values.get("ULTRON_LLM_MODEL", "auto:smart").strip()
        if model not in FREE_LLM_PROFILES:
            raise ProviderConfigurationError(
                "Free-LLM Router model must be an allowlisted auto profile"
            )
        allowed_provider_slugs = frozenset(
            item.strip().lower()
            for item in values.get("ULTRON_LLM_ALLOWED_PROVIDER_SLUGS", "").split(",")
            if item.strip()
        )
        if not allowed_provider_slugs:
            raise ProviderConfigurationError(
                "Free-LLM Router no-card provider allowlist is not configured"
            )
        base_url = _router_base_url(
            values.get("ULTRON_LLM_BASE_URL", FREE_LLM_LOCAL_BASE_URL), values
        )
        return LLMConfig(
            provider="free-llm-router",
            base_url=base_url,
            api_key=api_key,
            model=model,
            allowed_provider_slugs=allowed_provider_slugs,
        )

    raise ProviderConfigurationError(f"LLM provider {provider!r} is not allowlisted")


def request_completion_json(
    config: LLMConfig,
    messages: list[dict[str, str]],
    request_json: Callable[[str, str, dict[str, Any] | None], dict[str, Any]],
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    """Fetch a provider-safe model, request JSON text, and return parsed output."""
    if config.provider == "openrouter":
        catalogue = request_json(f"{config.base_url}/models", config.api_key)
        models = catalogue.get("data")
        if not isinstance(models, list):
            raise TypeError("OpenRouter model catalogue is invalid")
        model_id = select_free_model(models, config.model_allowlist)
    elif config.provider == "local-ollama":
        catalogue = request_json(f"{config.base_url}/models", config.api_key)
        models = catalogue.get("data")
        if not isinstance(models, list):
            raise TypeError("local Ollama model catalogue is invalid")
        if not any(
            isinstance(item, dict) and item.get("id") == config.model
            for item in models
        ):
            raise RuntimeError("local Ollama model is not installed; no external provider fallback attempted")
        model_id = config.model
    elif config.provider == "ai-horde-anonymous":
        catalogue = request_json(f"{config.base_url}/v2/status/models?type=text", config.api_key)
        if not isinstance(catalogue, list):
            raise TypeError("AI Horde text model catalogue is invalid")
        available = {
            item.get("name"): item
            for item in catalogue
            if isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and int(item.get("count", 0)) > 0
        }
        model_id = next(
            (candidate for candidate in AI_HORDE_PREFERRED_MODELS if candidate in available),
            None,
        )
        if model_id is None:
            raise RuntimeError("AI Horde has no preferred free text model with an online worker")
        prompt = "\n\n".join(
            f"{message['role'].upper()}: {message['content']}" for message in messages
        )
        base_payload = {
            "prompt": prompt,
            "models": [model_id],
            "params": {"max_length": 256, "max_context_length": 4096, "temperature": 0.2, "n": 1},
            "allow_downgrade": False,
        }
        quote = request_json(
            f"{config.base_url}/v2/generate/text/async",
            config.api_key,
            {**base_payload, "dry_run": True},
        )
        try:
            quoted_kudos = float(quote.get("kudos"))
        except (TypeError, ValueError):
            raise RuntimeError("AI Horde dry-run did not return a valid zero-cost quote") from None
        if quoted_kudos != 0:
            raise RuntimeError("AI Horde dry-run is not free; request was not submitted")
        submitted = request_json(
            f"{config.base_url}/v2/generate/text/async",
            config.api_key,
            base_payload,
        )
        request_id = submitted.get("id")
        if not isinstance(request_id, str) or not request_id:
            raise RuntimeError("AI Horde did not return a generation request id")
        status = {}
        for _ in range(60):
            status = request_json(
                f"{config.base_url}/v2/generate/text/status/{request_id}",
                config.api_key,
            )
            if status.get("faulted"):
                raise RuntimeError("AI Horde generation failed")
            if status.get("done"):
                break
            if status.get("is_possible") is False:
                raise RuntimeError("AI Horde reports no eligible worker; no provider fallback attempted")
            time.sleep(3)
        else:
            raise RuntimeError("AI Horde generation timed out; no provider fallback attempted")
        generations = status.get("generations")
        if not isinstance(generations, list) or not generations:
            raise RuntimeError("AI Horde completed without a text generation")
        generation = next(
            (item for item in generations if isinstance(item, dict) and item.get("state") == "ok"),
            None,
        )
        if generation is None or not isinstance(generation.get("text"), str):
            raise RuntimeError("AI Horde returned no usable text generation")
        try:
            parsed = json.loads(generation["text"])
        except json.JSONDecodeError:
            raise RuntimeError("AI Horde response did not contain valid structured analysis") from None
        usage = {
            "request_id": request_id,
            "quoted_kudos": quoted_kudos,
            "actual_kudos": status.get("kudos", submitted.get("kudos", 0)),
            "worker_name": generation.get("worker_name"),
            "generation_state": generation.get("state"),
        }
        actual_model = generation.get("model")
        model_name = actual_model if isinstance(actual_model, str) and actual_model else model_id
        return parsed, model_name, usage
    elif config.provider == "free-llm-router":
        ready = request_json(f"{config.base_url}/models?ready=1&all=1", config.api_key)
        models = ready.get("data")
        if not isinstance(models, list) or not models:
            raise RuntimeError("Free-LLM Router has no ready free models")
        ready_provider_slugs: set[str] = set()
        for item in models:
            identifier = item.get("id") if isinstance(item, dict) else None
            if not isinstance(identifier, str) or "/" not in identifier:
                raise RuntimeError("Free-LLM Router returned a model without provider identity")
            ready_provider_slugs.add(identifier.split("/", 1)[0].lower())
        if not ready_provider_slugs.issubset(config.allowed_provider_slugs):
            raise RuntimeError("Free-LLM Router has ready models outside the no-card provider allowlist")
        model_id = config.model
    else:
        raise ProviderConfigurationError("LLM provider is not allowlisted")

    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 700,
    }
    if config.provider == "local-ollama":
        payload["response_format"] = {"type": "json_object"}
    response = request_json(f"{config.base_url}/chat/completions", config.api_key, payload)
    try:
        content = response["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise TypeError("message content is not text")
        parsed = json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise RuntimeError("LLM provider response did not contain valid structured analysis") from None

    actual_model = response.get("model")
    model_name = actual_model if isinstance(actual_model, str) and actual_model else model_id
    if config.provider == "ai-horde-anonymous":
        horde = response.get("x_horde", {})
        usage = {"x_horde": horde} if isinstance(horde, dict) else {}
    else:
        usage = response.get("usage", {})
    return parsed, model_name, usage if isinstance(usage, dict) else {}
