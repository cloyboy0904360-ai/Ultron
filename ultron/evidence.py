"""Structured evidence encoding with strict size and privacy safeguards."""
from __future__ import annotations

import json
from typing import Any

from ultron.ai_adapter import PERSONAL_DATA_PATTERN, SECRET_PATTERN

MAX_EVIDENCE_CHARS = 6000
SENSITIVE_KEYS = frozenset({
    "password", "api_key", "access_token", "refresh_token", "client_secret",
    "payment_details", "recovery_answers", "authorization", "secret",
    "email", "phone", "address", "postcode", "full_name", "customer_name",
    "date_of_birth", "dob", "national_insurance", "bank_account", "sort_code",
    "card_number", "billing_address", "delivery_address",
})


def _contains_sensitive_key(value: Any) -> bool:
    if isinstance(value, dict):
        for key, nested in value.items():
            normalised_key = str(key).strip().lower().replace("-", "_").replace(" ", "_")
            if normalised_key in SENSITIVE_KEYS or _contains_sensitive_key(nested):
                return True
    elif isinstance(value, (list, tuple)):
        return any(_contains_sensitive_key(item) for item in value)
    return False


def encode_evidence(evidence: dict[str, Any], max_chars: int = MAX_EVIDENCE_CHARS) -> str:
    """Return compact JSON only when the evidence is bounded and contains no secrets/PII."""
    if not isinstance(evidence, dict):
        raise TypeError("evidence must be a JSON object")
    if type(max_chars) is not int or max_chars < 1:
        raise ValueError("max_chars must be a positive integer")
    if _contains_sensitive_key(evidence):
        raise ValueError("evidence contains sensitive data and was withheld")
    if evidence.get("external_actions_performed") is True:
        raise ValueError("evidence cannot claim unapproved external actions")
    try:
        encoded = json.dumps(evidence, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise TypeError("evidence must contain JSON-serializable values") from None
    if len(encoded) > max_chars:
        raise ValueError("evidence exceeds the size limit")
    if SECRET_PATTERN.search(encoded) or PERSONAL_DATA_PATTERN.search(encoded):
        raise ValueError("evidence contains sensitive data and was withheld")
    return encoded
