"""Shared, fail-closed OpenAI-compatible LLM provider adapter for ULTRON."""
from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from ultron.model_policy import select_free_model

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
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

    if provider == "free-llm-router":
        api_key = (
            values.get("ULTRON_LLM_API_KEY", "").strip()
            or values.get("FREE_LLM_API_KEY", "").strip()
        )
        if not api_key:
            raise ProviderConfigurationError("Free-LLM Router key is not configured")
        model = values.get("ULTRON_LLM_MODEL", "auto:smart").strip()
        if model not in FREE_LLM_PROFILES:
            raise ProviderConfigurationError(
                "Free-LLM Router model must be an allowlisted auto profile"
            )
        base_url = _router_base_url(
            values.get("ULTRON_LLM_BASE_URL", FREE_LLM_LOCAL_BASE_URL), values
        )
        return LLMConfig(
            provider="free-llm-router",
            base_url=base_url,
            api_key=api_key,
            model=model,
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
    elif config.provider == "free-llm-router":
        ready = request_json(f"{config.base_url}/models?ready=1", config.api_key)
        models = ready.get("data")
        if not isinstance(models, list) or not models:
            raise RuntimeError("Free-LLM Router has no ready free models")
        model_id = config.model
    else:
        raise ProviderConfigurationError("LLM provider is not allowlisted")

    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 700,
    }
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
    usage = response.get("usage", {})
    return parsed, model_name, usage if isinstance(usage, dict) else {}
