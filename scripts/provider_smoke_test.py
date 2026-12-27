"""Perform one bounded, read-only Groq Free-plan connection check."""
from __future__ import annotations

import json
import os
import sys

from ultron.ai_adapter import run_analysis

EXPECTED_PROVIDER = "groq"
EXPECTED_MODEL = "openai/gpt-oss-20b"


def main() -> int:
    if os.environ.get("ULTRON_LLM_PROVIDER") != EXPECTED_PROVIDER:
        raise RuntimeError("smoke test only permits the approved Groq provider")
    if os.environ.get("ULTRON_LLM_MODEL") != EXPECTED_MODEL:
        raise RuntimeError("smoke test only permits the approved Groq free-tier model")
    if os.environ.get("ULTRON_AI_ENABLED", "").lower() != "true":
        raise RuntimeError("AI must be explicitly enabled for this one-request smoke test")
    if os.environ.get("ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ", "").lower() != "true":
        raise RuntimeError("explicit Groq Free-plan confirmation is required")
    if not os.environ.get("GROQ_API_KEY", "").strip():
        raise RuntimeError("GROQ_API_KEY repository secret is missing")

    result = run_analysis(
        "REVENUE",
        "nova",
        "Return a brief structured connection-test response. State only that "
        "the configured LLM endpoint received this request and returned a valid "
        "structured response. Do not claim any external action was performed.",
    )
    if result.get("provider") != EXPECTED_PROVIDER or result.get("model") != EXPECTED_MODEL:
        raise RuntimeError("provider response metadata did not match the approved configuration")
    if result.get("status") != "NOT_VERIFIED" or result.get("external_actions_performed") is not False:
        raise RuntimeError("analysis result did not preserve ULTRON's NOT_VERIFIED safety status")

    print(json.dumps({
        "connection_status": "VERIFIED",
        "analysis_status": result["status"],
        "provider": EXPECTED_PROVIDER,
        "model": EXPECTED_MODEL,
        "external_actions_performed": False,
        "provider_usage": result.get("provider_usage", {}),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, ValueError, PermissionError, TypeError, KeyError) as exc:
        # Print a safe error category/message only; never print request headers or keys.
        print(f"Groq smoke test blocked or failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
