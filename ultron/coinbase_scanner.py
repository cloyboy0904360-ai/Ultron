"""Read-only Coinbase Advanced Trade public-market scanner.

No API key is used. This module only reads public product and candle data.
It contains no order, account, transfer, or trading functionality.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://api.coinbase.com/api/v3/brokerage"
USER_AGENT = "ULTRON-ReadOnly-Market-Scanner/1.0"
QUOTE_CURRENCIES = {"USD", "USDC", "GBP"}


def _get_json(url: str, timeout: float = 15.0) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Coinbase public request failed: {exc}") from exc


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def list_spot_products(fetch_json: Callable[[str], dict[str, Any]] = _get_json) -> list[dict[str, Any]]:
    """Return online spot products quoted in USD, USDC or GBP."""
    url = f"{BASE_URL}/market/products?{urlencode({'product_type': 'SPOT', 'limit': 250})}"
    payload = fetch_json(url)
    products = payload.get("products", [])
    return [
        product for product in products
        if product.get("status") == "online"
        and product.get("quote_currency_id") in QUOTE_CURRENCIES
        and product.get("trading_disabled") is not True
    ]


def scan_product(
    product: dict[str, Any],
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
    now: int | None = None,
) -> dict[str, Any]:
    """Calculate transparent 24-hour movement and volume from hourly candles."""
    product_id = product["product_id"]
    end = int(now if now is not None else time.time())
    start = end - (26 * 60 * 60)
    query = urlencode({"start": start, "end": end, "granularity": "ONE_HOUR"})
    url = f"{BASE_URL}/market/products/{product_id}/candles?{query}"
    payload = fetch_json(url)
    candles = sorted(payload.get("candles", []), key=lambda row: int(row["start"]))
    if len(candles) < 20:
        raise ValueError(f"Insufficient hourly candle history for {product_id}")

    first = candles[0]
    latest = candles[-1]
    open_price = _number(first.get("open"))
    close_price = _number(latest.get("close"))
    if open_price <= 0 or close_price <= 0:
        raise ValueError(f"Invalid candle prices for {product_id}")

    change_pct = ((close_price - open_price) / open_price) * 100
    volume = sum(_number(candle.get("volume")) for candle in candles)
    high = max(_number(candle.get("high")) for candle in candles)
    low = min(_number(candle.get("low")) for candle in candles)
    range_pct = ((high - low) / open_price) * 100

    if change_pct >= 3:
        signal = "BULLISH_MOMENTUM"
    elif change_pct <= -3:
        signal = "BEARISH_MOMENTUM"
    else:
        signal = "NEUTRAL"

    return {
        "product_id": product_id,
        "base_currency": product.get("base_currency_id"),
        "quote_currency": product.get("quote_currency_id"),
        "price": close_price,
        "change_24h_pct": round(change_pct, 3),
        "volume_24h_base_estimate": round(volume, 8),
        "range_24h_pct": round(range_pct, 3),
        "signal": signal,
        "candle_count": len(candles),
        "latest_candle_utc": datetime.fromtimestamp(
            int(latest["start"]), UTC
        ).isoformat(),
    }


def scan_market(
    *,
    max_products: int = 40,
    workers: int = 5,
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
) -> dict[str, Any]:
    """Scan a bounded set of public spot pairs and rank their 24h movement."""
    if not 1 <= max_products <= 100:
        raise ValueError("max_products must be between 1 and 100")
    if not 1 <= workers <= 10:
        raise ValueError("workers must be between 1 and 10")

    products = list_spot_products(fetch_json)
    # Keep the first bounded set returned by Coinbase; no unsupported volume
    # ranking is inferred from product metadata.
    selected = products[:max_products]
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(scan_product, p, fetch_json): p["product_id"] for p in selected}
        for future in as_completed(futures):
            product_id = futures[future]
            try:
                results.append(future.result())
            except (RuntimeError, ValueError, KeyError, TypeError) as exc:
                errors.append({"product_id": product_id, "error": str(exc)})

    results.sort(key=lambda row: abs(row["change_24h_pct"]), reverse=True)
    return {
        "status": "COMPLETE" if results and not errors else "PARTIAL" if results else "FAILED",
        "source": "Coinbase Advanced Trade public market data",
        "scanned_at_utc": datetime.now(UTC).isoformat(),
        "products_requested": len(selected),
        "products_scanned": len(results),
        "errors": errors,
        "top_movers": results[:10],
        "all_results": results,
        "read_only": True,
        "trading_enabled": False,
        "disclaimer": "Market signals are descriptive, not buy/sell instructions or predictions.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan Coinbase public crypto markets (read-only).")
    parser.add_argument("--limit", type=int, default=40, help="Maximum spot pairs to scan (1-100).")
    args = parser.parse_args()
    try:
        report = scan_market(max_products=args.limit)
    except (RuntimeError, ValueError) as exc:
        print(json.dumps({"status": "FAILED", "error": str(exc), "read_only": True}), file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0 if report["products_scanned"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
