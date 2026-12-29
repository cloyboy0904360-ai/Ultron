"""Run the approved AIRWISE UK Shark script through anonymous free AI Horde."""
from __future__ import annotations

import json

from ultron.ai_adapter import run_analysis

PROMPT = """Review and improve this short-form faceless affiliate video script for AIRWISE UK.

Product: Shark NeverChange5 Air Purifier.
Audience: UK consumers.
Style: concise, factual, engaging, anonymous brand; no personal names.
Script draft:
HOOK: "Still buying air purifier filters every year?"
PROBLEM: "Many air purifiers rely on replacement filters, which can add ongoing cost."
PRODUCT: "The Shark NeverChange5 is designed with a washable outer filter. Shark says its HEPA filter can last up to five years."
CTA: "Check the current TikTok Shop listing for the exact model, price and details."

Task: return a polished, natural 20-30 second voiceover script in the summary field, with matching on-screen text and a caption/CTA if space allows. In findings, identify claims that need checking against the exact official Shark product page. Do not invent a price, discount, performance statistic, health benefit, or guarantee. Attribute the up-to-five-year HEPA claim explicitly to Shark, and say it must be checked against the exact model. Do not claim a post was published or a sale occurred. Return only the required ULTRON JSON schema.
"""


def main() -> int:
    result = run_analysis("REVENUE", "nova", PROMPT)
    if result.get("provider") != "local-ollama":
        raise RuntimeError("unexpected provider; refusing external-provider result")
    if result.get("status") != "NOT_VERIFIED" or result.get("external_actions_performed") is not False:
        raise RuntimeError("analysis result failed ULTRON safety validation")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
