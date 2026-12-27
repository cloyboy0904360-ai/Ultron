"""Load the canonical ULTRON operating protocol for every runtime worker."""
from __future__ import annotations

import re
from pathlib import Path

CORE_PROTOCOL_VERSION = "1.1.0"
CORE_PROTOCOL_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "GLOBAL_AGENT_OPERATING_STANDARD.md"
)
MAX_CORE_PROTOCOL_CHARS = 24_000


def load_core_protocol() -> str:
    """Return the canonical protocol, failing closed on missing or stale policy."""
    try:
        content = CORE_PROTOCOL_PATH.read_text(encoding="utf-8")
    except OSError:
        raise RuntimeError("ULTRON core operating protocol is unavailable") from None

    if not content.strip() or len(content) > MAX_CORE_PROTOCOL_CHARS:
        raise RuntimeError("ULTRON core operating protocol is empty or exceeds its size limit")

    match = re.search(r"^\*\*Protocol version:\*\* `([^\`]+)`$", content, re.MULTILINE)
    if not match or match.group(1) != CORE_PROTOCOL_VERSION:
        raise RuntimeError("ULTRON core operating protocol version is missing or unsupported")

    required = (
        "ULTRON CORE",
        "ONE REVENUE OPPORTUNITY",
        "INSPECT → IDENTIFY FLAWS → REPRODUCE → FIX → TEST → VERIFY",
        "£0 upfront",
    )
    if any(marker not in content for marker in required):
        raise RuntimeError("ULTRON core operating protocol is incomplete")

    return content.strip()
