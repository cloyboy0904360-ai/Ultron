"""Read-only live API adapters for the Etsy and eBay seller accounts.

This module intentionally exposes GET-only operations. It does not publish or
edit listings, create shipments, send messages, issue refunds, or change account
settings.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from typing import Any

ETSY_API_BASE = "https://openapi.etsy.com/v3/application"
EBAY_API_BASE = "https://api.ebay.com"
MAX_RESPONSE_BYTES = 2_000_000
PAGE_SIZE = 100


def _get_json(url: str, headers: dict[str, str]) -> dict[str, Any]:
    request = urllib.request.Request(url, headers=headers, method="GET")
    if request.data is not None or request.get_method() != "GET":
        raise RuntimeError("marketplace adapter permits GET requests only")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        raise RuntimeError("marketplace read request failed; credentials and response were not logged") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise RuntimeError("marketplace response exceeded the configured size limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("marketplace returned invalid JSON") from None
    if not isinstance(payload, dict):
        raise RuntimeError("marketplace returned an unexpected response shape")
    return payload


def _required_env(name: str, label: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{label} is not configured")
    return value


def _nonnegative_count(value: Any, label: str) -> int:
    if type(value) is not int or value < 0:
        raise RuntimeError(f"marketplace returned an invalid {label}")
    return value


def read_etsy_snapshot() -> dict[str, Any]:
    """Read the authenticated Etsy seller, shop, active listings and receipts."""
    api_key = _required_env("ETSY_API_KEY", "Etsy credentials")
    access_token = _required_env("ETSY_ACCESS_TOKEN", "Etsy credentials")
    shop_id = _required_env("ETSY_SHOP_ID", "Etsy credentials")
    if not shop_id.isdigit() or int(shop_id) <= 0:
        raise ValueError("ETSY_SHOP_ID must be a positive integer")
    headers = {
        "x-api-key": api_key,
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

    user = _get_json(f"{ETSY_API_BASE}/users/me", headers)
    shop = _get_json(f"{ETSY_API_BASE}/shops/{shop_id}", headers)
    active = _get_json(
        f"{ETSY_API_BASE}/shops/{shop_id}/listings/active?limit={PAGE_SIZE}&offset=0",
        headers,
    )
    receipts = _get_json(
        f"{ETSY_API_BASE}/shops/{shop_id}/receipts?limit={PAGE_SIZE}&offset=0",
        headers,
    )
    if str(shop.get("shop_id", "")) != shop_id:
        raise RuntimeError("Etsy returned a different shop identity than configured")
    active_results = active.get("results", [])
    receipt_results = receipts.get("results", [])
    if not isinstance(active_results, list) or not isinstance(receipt_results, list):
        raise RuntimeError("Etsy returned invalid listing or receipt records")
    active_count = _nonnegative_count(active.get("count"), "active listing count")
    receipt_count = _nonnegative_count(receipts.get("count"), "receipt count")

    safe_receipts = []
    for receipt in receipt_results:
        if not isinstance(receipt, dict):
            continue
        total = receipt.get("grandtotal") or {}
        safe_receipts.append({
            "receipt_id": receipt.get("receipt_id"),
            "is_paid": receipt.get("is_paid"),
            "is_shipped": receipt.get("is_shipped"),
            "is_delivered": receipt.get("is_delivered"),
            "total": total.get("amount") if isinstance(total, dict) else None,
            "total_divisor": total.get("divisor") if isinstance(total, dict) else None,
            "currency": total.get("currency_code") if isinstance(total, dict) else None,
        })

    return {
        "source": "etsy-live",
        "captured_at": datetime.now(UTC).isoformat(),
        "account": {
            "user_id": user.get("user_id"),
            "shop_id": int(shop_id),
            "shop_name": shop.get("shop_name"),
            "currency": shop.get("currency_code"),
        },
        "active_listing_count": active_count,
        "active_listings_returned": len(active_results),
        "active_listings_partial": active_count > len(active_results),
        "receipt_count": receipt_count,
        "receipts_returned": len(safe_receipts),
        "receipts_partial": receipt_count > len(safe_receipts),
        "receipts": safe_receipts,
        "read_only": True,
    }


def read_ebay_snapshot() -> dict[str, Any]:
    """Read the authenticated eBay identity, published offers and recent orders."""
    token = _required_env("EBAY_ACCESS_TOKEN", "eBay access token")
    marketplace_id = os.environ.get("EBAY_MARKETPLACE_ID", "EBAY_GB").strip()
    if marketplace_id != "EBAY_GB":
        raise ValueError("only the approved EBAY_GB marketplace is enabled")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "X-EBAY-C-MARKETPLACE-ID": marketplace_id,
    }

    identity = _get_json(f"{EBAY_API_BASE}/commerce/identity/v1/user/", headers)
    query = urllib.parse.urlencode({"limit": PAGE_SIZE, "offset": 0})
    offers = _get_json(f"{EBAY_API_BASE}/sell/inventory/v1/offer?{query}", headers)
    orders = _get_json(f"{EBAY_API_BASE}/sell/fulfillment/v1/order?{query}", headers)
    offer_rows = offers.get("offers", [])
    order_rows = orders.get("orders", [])
    if not isinstance(offer_rows, list) or not isinstance(order_rows, list):
        raise RuntimeError("eBay returned invalid offer or order records")
    offer_count = _nonnegative_count(offers.get("total", len(offer_rows)), "offer count")
    order_count = _nonnegative_count(orders.get("total", len(order_rows)), "order count")

    safe_orders = []
    for order in order_rows:
        if not isinstance(order, dict):
            continue
        pricing = order.get("pricingSummary") or {}
        total = pricing.get("total") or {}
        safe_orders.append({
            "order_id": order.get("orderId"),
            "created_at": order.get("creationDate"),
            "payment_status": order.get("orderPaymentStatus"),
            "fulfilment_status": order.get("orderFulfillmentStatus"),
            "total": total.get("value") if isinstance(total, dict) else None,
            "currency": total.get("currency") if isinstance(total, dict) else None,
        })

    return {
        "source": "ebay-live",
        "captured_at": datetime.now(UTC).isoformat(),
        "account": {
            "username": identity.get("username"),
            "marketplace_id": marketplace_id,
        },
        "published_offer_count": offer_count,
        "offers_returned": len(offer_rows),
        "offers_partial": offer_count > len(offer_rows),
        "order_count": order_count,
        "orders_returned": len(safe_orders),
        "orders_partial": order_count > len(safe_orders),
        "orders": safe_orders,
        "read_only": True,
    }


def read_marketplace_snapshot() -> dict[str, Any]:
    """Read both approved sales channels; fail the task if either channel is unavailable."""
    etsy = read_etsy_snapshot()
    ebay = read_ebay_snapshot()
    if etsy["account"].get("shop_name") != "Recovery369":
        raise RuntimeError("Etsy shop identity does not match the approved Recovery369 account")
    if ebay["account"].get("username") != "children369":
        raise RuntimeError("eBay seller identity does not match the approved children369 account")
    return {
        "status": "LIVE_READ_ONLY_DATA",
        "captured_at": datetime.now(UTC).isoformat(),
        "etsy": etsy,
        "ebay": ebay,
        "external_actions_performed": False,
    }
