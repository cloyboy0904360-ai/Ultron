"""Fail-closed model selection for zero-priced OpenRouter models."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def select_free_model(catalogue: list[dict[str, Any]], allowlist: str) -> str:
    """Select the first explicitly allowlisted model after verifying both prices are zero."""
    allowed = [item.strip() for item in allowlist.split(",") if item.strip()]
    if not allowed:
        raise ValueError("free model allowlist is empty")
    model_id = allowed[0]
    if not model_id.endswith(":free"):
        raise ValueError("allowlisted model must use the :free variant")

    model = next((item for item in catalogue if item.get("id") == model_id), None)
    if model is None:
        raise ValueError(f"allowlisted model {model_id!r} is not available in the catalogue")
    pricing = model.get("pricing")
    if not isinstance(pricing, dict):
        raise ValueError("model pricing is missing")
    for field in ("prompt", "completion"):
        value = pricing.get(field)
        if value is None:
            raise ValueError(f"model {field} pricing is missing")
        try:
            price = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError(f"model {field} pricing is invalid") from None
        if not price.is_finite() or price != 0:
            raise ValueError(f"model {field} price is not zero")
    return model_id
