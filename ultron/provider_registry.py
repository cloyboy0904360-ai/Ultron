"""Fixed, fail-closed registry for explicitly verified free-tier LLM models.

Provider availability and free-tier terms change. Only models with an
independently checked, zero-priced plan are enabled in each provider allowlist.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

PROVIDERS: dict[str, dict[str, Any]] = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "free_models": frozenset({"openai/gpt-oss-20b"}),
    },
    "nvidia_nim": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "api_key_env": "NVIDIA_API_KEY",
        "free_models": frozenset(),
    },
    "ovhcloud": {
        "base_url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "api_key_env": "OVHCLOUD_AI_API_KEY",
        "free_models": frozenset(),
    },
    "chutes": {
        "base_url": "https://llm.chutes.ai/v1",
        "api_key_env": "CHUTES_API_KEY",
        "free_models": frozenset(),
    },
    "llm7": {
        "base_url": "https://api.llm7.io/v1",
        "api_key_env": "LLM7_API_KEY",
        "free_models": frozenset(),
    },
}


def list_supported_providers() -> tuple[str, ...]:
    """Return provider identifiers; only allowlisted models can be activated."""
    return tuple(PROVIDERS)


def get_provider_config(env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Resolve one explicitly enabled provider without accepting arbitrary URLs."""
    values = os.environ if env is None else env
    if values.get("ULTRON_AI_ENABLED", "").lower() != "true":
        raise RuntimeError("ULTRON AI is disabled")

    provider = values.get("ULTRON_LLM_PROVIDER", "").strip().lower()
    if provider not in PROVIDERS:
        raise ValueError("LLM provider is not allowlisted")

    confirmation_name = f"ULTRON_LLM_ZERO_COST_CONFIRMED_{provider.upper()}"
    if values.get(confirmation_name, "").lower() != "true":
        raise PermissionError(
            "provider is blocked until its zero-cost terms and limits are verified"
        )

    model = values.get("ULTRON_LLM_MODEL", "").strip()
    if not model or len(model) > 200 or any(char.isspace() for char in model):
        raise ValueError("an explicit valid LLM model ID is required")
    if model not in PROVIDERS[provider]["free_models"]:
        raise ValueError("model is not approved for free-tier use with this provider")

    key_name = PROVIDERS[provider]["api_key_env"]
    api_key = values.get(key_name, "").strip()
    if not api_key:
        raise RuntimeError(f"{key_name} API key is not configured")

    return {
        "provider": provider,
        "base_url": PROVIDERS[provider]["base_url"],
        "model": model,
        "api_key": api_key,
    }
