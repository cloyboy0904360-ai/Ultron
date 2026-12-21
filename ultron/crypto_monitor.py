"""Free public-market crypto monitoring; signals are estimates, never trade instructions."""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import UTC, datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.binance.com"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "PUMPUSDT",
           "ENAUSDT", "MEGAUSDT", "USUALUSDT", "ZECUSDT", "CASHCATUSDT")
UA = "ULTRON-Crypto-Monitor/1.0"


def fetch_json(url: str, timeout: float = 12.0):
    req = Request(url, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Public market request failed: {exc}") from exc


def ema(values: list[float], period: int) -> float:
    if len(values) < period:
        raise ValueError(f"Need at least {period} values for EMA")
    alpha = 2 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result = alpha * value + (1 - alpha) * result
    return result


def rsi(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        raise ValueError(f"Need more than {period} closes for RSI")
    changes = [b - a for a, b in zip(values, values[1:])]
    gains = sum(max(x, 0) for x in changes[-period:]) / period
    losses = sum(max(-x, 0) for x in changes[-period:]) / period
    if losses == 0:
        return 100.0 if gains else 50.0
    rs = gains / losses
    return 100 - 100 / (1 + rs)


def assess_signal(snapshot: dict) -> dict:
    signals = list(snapshot.get("signals", []))
    bullish = sum("bullish" in s or s in {"rsi_momentum", "volume_confirmation"} for s in signals)
    bearish = sum("bearish" in s for s in signals)
    agreeing = max(bullish, bearish)
    direction = "up" if bullish > bearish else "down" if bearish > bullish else ""
    confidence = min(90, 45 + agreeing * 7) if direction else 0
    if agreeing < 3 or confidence < 60:
        lean = "No strong signal"
        horizon = "30m–4h"
    else:
        lean = "Spike up" if direction == "up" else "Dip"
        horizon = "30m–4h"
    return {
        **snapshot, "lean": lean, "confidence_pct": confidence,
        "horizon": horizon, "signals": signals,
    }


def _levels(candles: list, price: float) -> tuple[float, float]:
    lows = [float(row[3]) for row in candles[-24:]]
    highs = [float(row[2]) for row in candles[-24:]]
    support = max((x for x in lows if x < price), default=min(lows))
    resistance = min((x for x in highs if x > price), default=max(highs))
    return support, resistance


def analyse_symbol(symbol: str, fetcher=fetch_json) -> dict:
    ticker = fetcher(f"{BASE}/api/v3/ticker/24hr?{urlencode({'symbol': symbol})}")
    price = float(ticker["lastPrice"])
    change = float(ticker["priceChangePercent"])
    volume = float(ticker["quoteVolume"])
    candles = fetcher(f"{BASE}/api/v3/klines?{urlencode({'symbol': symbol, 'interval': '1h', 'limit': 60})}")
    closes = [float(row[4]) for row in candles]
    volumes = [float(row[5]) for row in candles]
    e20, e50 = ema(closes, 20), ema(closes, 50)
    rsi14 = rsi(closes)
    signals = []
    if e20 > e50 and price > e20:
        signals.append("ema_bullish")
    elif e20 < e50 and price < e20:
        signals.append("ema_bearish")
    if rsi14 >= 55:
        signals.append("rsi_momentum")
    elif rsi14 <= 45:
        signals.append("rsi_bearish")
    if volumes[-1] > (sum(volumes[-21:-1]) / 20) * 1.5:
        signals.append("volume_confirmation")
    if change >= 3:
        signals.append("price_momentum_bullish")
    elif change <= -3:
        signals.append("price_momentum_bearish")
    support, resistance = _levels(candles, price)
    result = assess_signal({
        "symbol": symbol, "price": price, "change_24h_pct": change,
        "quote_volume_24h": volume, "rsi14": round(rsi14, 2),
        "ema20_1h": round(e20, 8), "ema50_1h": round(e50, 8),
        "support": support, "resistance": resistance,
        "invalidation": support if "bullish" in " ".join(signals) else resistance,
        "signals": signals,
    })
    result["volume_spike"] = bool(volumes[-1] > (sum(volumes[-21:-1]) / 20) * 3)
    return result


def render_report(results: list[dict], errors: dict[str, str], timestamp: str) -> str:
    changes = [r["change_24h_pct"] for r in results]
    mood = "Risk-on" if changes and sum(changes) / len(changes) > 1 else (
        "Risk-off" if changes and sum(changes) / len(changes) < -1 else "Neutral"
    )
    lines = [f"# ULTRON Crypto Monitor — {timestamp}", "", f"**Market mood:** {mood}", ""]
    for item in results:
        if item["lean"] == "No strong signal" and not item["volume_spike"]:
            continue
        lines += [
            f"## {item['symbol']} — {item['lean']}",
            f"- Price: {item['price']} | 24h: {item['change_24h_pct']:+.2f}%",
            f"- Confidence: {item['confidence_pct']}% | Horizon: {item['horizon']}",
            f"- Signals: {', '.join(item['signals']) or 'none'}",
            f"- Support: {item['support']} | Resistance: {item['resistance']}",
            f"- Invalidation: {item['invalidation']}",
            f"- Volume spike above 3x recent hourly average: {item['volume_spike']}", "",
        ]
    if not any(r["lean"] != "No strong signal" or r["volume_spike"] for r in results):
        lines += ["No strong signal across monitored symbols.", ""]
    if errors:
        lines += ["## Data-source errors"] + [f"- {k}: {v}" for k, v in errors.items()]
    lines += ["", "Not financial advice. Probabilities are estimates, not guarantees.", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="crypto_monitor_log.md")
    args = parser.parse_args()
    results, errors = [], {}
    for symbol in SYMBOLS:
        try:
            results.append(analyse_symbol(symbol))
        except (RuntimeError, KeyError, TypeError, ValueError, IndexError) as exc:
            errors[symbol] = str(exc)
        time.sleep(0.15)
    timestamp = datetime.now(UTC).isoformat()
    report = render_report(results, errors, timestamp)
    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write(report)
    print(json.dumps({
        "status": "COMPLETED" if results else "BLOCKED",
        "symbols_requested": len(SYMBOLS), "symbols_analysed": len(results),
        "source_errors": errors, "report": args.output,
    }, indent=2))
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
