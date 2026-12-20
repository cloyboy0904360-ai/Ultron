---
name: crypto-dip-analysis
description: Read-only spot-crypto dip screening for NOVA using Coinbase public market data. Use to distinguish a potentially constructive pullback from a breakdown or falling-knife condition.
---

# Crypto Dip Analysis Skill

## Mission
Find and explain *potential* spot-market pullbacks worth watching. A percentage decline alone is never a buy signal.

## Required checks
1. Use public, read-only spot market data. Record exchange, product ID, quote currency, candle interval, retrieval time and candle coverage.
2. Confirm the decline against multiple horizons (24h, 7d and 30d when available); identify whether it is a normal pullback within an uptrend or a broader downtrend.
3. Check 1h, 4h and 1d trend alignment. A lower-timeframe bounce against a falling daily trend is weak evidence.
4. Check RSI(14), MACD, EMA20/50/200, ATR, relative volume and VWAP only when enough valid candles exist. State unavailable indicators explicitly.
5. Look for confirmation: price stabilisation, higher low, reclaim of a relevant level, improving momentum and volume participation. Do not treat oversold RSI as sufficient.
6. Compare BTC market direction and broad market regime before ranking altcoins. Flag high correlation and concentration.
7. Identify the level or condition that invalidates the setup. If no defensible invalidation can be calculated, classify as WATCH/INSUFFICIENT DATA.
8. Rank by evidence confluence and downside risk, not by percentage drop or headline hype.

## Classification
- WATCH: decline detected, but confirmation is absent or incomplete.
- POTENTIAL SETUP: broader context is not strongly adverse and at least two independent confirmation groups support stabilisation; still not a buy instruction.
- AVOID / BREAKDOWN RISK: daily trend deterioration, support failure, expanding downside volatility, weak participation or major unresolved data/news risk.
- INSUFFICIENT DATA: stale, incomplete, inconsistent or too-short history.

## Required alert fields
Symbol/product; current observed price; 24h/7d/30d change if available; RSI and timeframe; trend alignment; relative-volume evidence; nearby support/invalidation; BTC regime; classification; confidence rationale; missing data; source and timestamp.

## Alert discipline
Notify only on a new classification or a materially improved evidence score. Apply a per-symbol cooldown and deduplicate repeated alerts. Never alert solely because a coin has fallen by a fixed percentage. Include both the positive case and the strongest counterargument.

## Safety
Read-only. No Coinbase credentials are required for public endpoints. Never call private account, order, transfer, deposit, withdrawal or trading endpoints. Never place a trade or tell the user to buy a named asset. Describe candidates as research watchlist items only.
