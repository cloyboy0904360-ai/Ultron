"""Run the approved AIRWISE UK Shark script through local free Ollama."""
from __future__ import annotations

import json

from ultron.ai_adapter import run_analysis

PROMPT = """You are editing an AIRWISE UK affiliate video script. Return the exact ULTRON JSON schema only.

Product: Shark NeverChange5 Air Purifier. Audience: UK consumers. Anonymous brand; no personal names.
Create a 20-30 second voiceover of approximately 55-70 words. Use a clear hook, one simple benefit, and a calm call to action.

Required facts and wording:
- Say the outer filter is washable.
- Attribute the lifespan claim explicitly: "Shark says the HEPA filter can last up to five years." Do not state this as an independently verified fact.
- Do not invent prices, discounts, health benefits, air-quality statistics, guarantees or technical specifications.
- Tell viewers to check the exact TikTok Shop listing for the model and current price.

Put all deliverables in the summary string using these exact labelled sections:
VOICEOVER:
ON-SCREEN TEXT:
CAPTION:

In findings, include at least one caution that the five-year claim must be checked against the exact official Shark NeverChange5 product page.
In next_steps, include at least one instruction to verify the live TikTok Shop model and price before publication.
In limitations, state that this run did not independently check the live listing or current price.

Draft to improve:
"Still buying air purifier filters every year? Many air purifiers rely on replacement filters, which can add ongoing cost. The Shark NeverChange5 has a washable outer filter. Shark says the HEPA filter can last up to five years. Check the current TikTok Shop listing for the exact model, price and details."
"""


def main() -> int:
    result = run_analysis("REVENUE", "nova", PROMPT)
    if result.get("provider") != "local-ollama":
        raise RuntimeError("unexpected provider; refusing external-provider result")
    if result.get("status") != "NOT_VERIFIED" or result.get("external_actions_performed") is not False:
        raise RuntimeError("analysis result failed ULTRON safety validation")
    if "Shark says the HEPA filter can last up to five years" not in result.get("summary", ""):
        raise RuntimeError("AIRWISE draft omitted required Shark attribution")
    if not result.get("findings") or not result.get("next_steps") or not result.get("limitations"):
        raise RuntimeError("AIRWISE draft omitted required verification notes")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
