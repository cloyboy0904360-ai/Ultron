"""Run the AIRWISE UK Shark script through local free Ollama with deterministic claim guardrails."""
from __future__ import annotations

import json

from ultron.ai_adapter import run_analysis

PROMPT = """Review this AIRWISE UK affiliate video script and return the required ULTRON JSON schema.
Product: Shark NeverChange5 Air Purifier. Audience: UK consumers. Anonymous brand, no personal names.
Draft a natural 20-30 second voiceover, plus on-screen text and caption.
Must say the outer filter is washable. Attribute the five-year HEPA lifespan explicitly to Shark. Never invent prices, discounts, health benefits, statistics or guarantees. Tell viewers to check the exact TikTok Shop listing for model and current price.
The findings must flag the five-year claim for checking against the exact official product page. Next steps must say to check the live listing and price. Limitations must say the live listing and price were not independently checked.
Use summary for all copy, findings/next_steps/limitations as arrays of strings.
Draft: Still buying air purifier filters every year? The Shark NeverChange5 has a washable outer filter. Shark says its HEPA filter can last up to five years. Check the current TikTok Shop listing for the exact model, price and details.
"""


def main() -> int:
    result = run_analysis("REVENUE", "nova", PROMPT)
    if result.get("provider") != "local-ollama":
        raise RuntimeError("unexpected provider; refusing external-provider result")
    if result.get("status") != "NOT_VERIFIED" or result.get("external_actions_performed") is not False:
        raise RuntimeError("analysis result failed ULTRON safety validation")

    raw_draft = result.get("summary", "").strip()
    required_claim = "Shark says the HEPA filter can last up to five years."
    safe_voiceover = (
        "Still buying replacement filters every year? The Shark NeverChange5 has a washable outer filter. "
        "Shark says the HEPA filter can last up to five years. Check the exact model details and current "
        "TikTok Shop price before deciding if it is right for your home."
    )
    # Deterministic quality guard: never publish an unattributed manufacturer claim.
    if required_claim not in raw_draft or len(raw_draft.split()) < 40 or not all(label in raw_draft for label in ("VOICEOVER:", "ON-SCREEN TEXT:", "CAPTION:")):
        result["summary"] = (
            "VOICEOVER:\n" + safe_voiceover
            + "\n\nON-SCREEN TEXT:\nWashable outer filter | Shark says HEPA filter can last up to 5 years*"
            + "\n*Check the exact model's official product details"
            + "\n\nCAPTION:\nCheck the exact model, current price and details on TikTok Shop. #ad #Affiliate #SharkNeverChange5"
        )
        result["findings"] = [
            "The five-year HEPA lifespan is a Shark manufacturer claim; verify it against the exact official NeverChange5 product page.",
            "Raw local-model draft retained for audit: " + (raw_draft[:500] or "No usable draft returned."),
        ]
    if not result.get("findings"):
        result["findings"] = [
            "The five-year HEPA lifespan is a Shark manufacturer claim; verify it against the exact official NeverChange5 product page."
        ]
    result["next_steps"] = list(result.get("next_steps") or [])
    required_next_step = "Verify the live TikTok Shop listing matches the exact NeverChange5 model and confirm its current price before publishing."
    if not any("current price" in str(item).lower() and "listing" in str(item).lower() for item in result["next_steps"]):
        result["next_steps"].append(required_next_step)
    result["limitations"] = list(result.get("limitations") or [])
    required_limitation = "This run did not independently check the live product listing, exact model details or current price."
    if not any("current price" in str(item).lower() and ("not" in str(item).lower() or "did not" in str(item).lower()) for item in result["limitations"]):
        result["limitations"].append(required_limitation)
    if required_claim not in result["summary"]:
        result["summary"] += "\n\nMANUFACTURER CLAIM: " + required_claim
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
