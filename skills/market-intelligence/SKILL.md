---
name: market-intelligence
description: Evidence-first market regime and cross-asset analysis for NOVA. Use for market scans, trend context, breadth, volatility, catalysts and watchlist prioritisation.
---

# Market Intelligence Skill

## Mission
Turn public market observations into a dated, source-linked market brief. Describe conditions; do not issue orders or promise outcomes.

## Required workflow
1. State the data provider, endpoint/source, retrieval timestamp and timezone.
2. Check source freshness, missing fields, candle completeness, quote currency and symbol identity. Report partial coverage and failed symbols.
3. Establish broad regime before ranking individual assets: benchmark trend, market breadth where available, volatility, volume participation and major scheduled/news catalysts.
4. Analyse at least 1h, 4h and 1d context when available. Never imply timeframes were checked if data is missing.
5. Separate observed facts, calculated indicators, model interpretation and unknowns.
6. Rank watchlist candidates by evidence quality and setup completeness, not by largest percentage move alone.
7. Include source links and enough numeric evidence for another reviewer to reproduce the conclusion.

## Core lenses
- Trend: EMA 20/50/200 alignment and slope; ADX only when computed from sufficient valid candles.
- Momentum: RSI(14), MACD and rate of change; do not interpret an oscillator in isolation.
- Volatility: ATR(14), Bollinger width and realised volatility; distinguish a price dip from a volatility shock.
- Participation: quote-volume change, relative volume and VWAP where valid data exists.
- Structure: recent swing highs/lows, support/resistance and breakout/reclaim evidence.
- Regime: trending, ranging, high-volatility or uncertain. Explain the evidence and conflicts.

## Output contract
Return: regime; benchmark context; scan coverage; top candidates; bullish evidence; bearish evidence; invalidation conditions; risk flags; data gaps; source URLs; checked-at timestamp.

## Prohibitions
No invented prices, indicators, news, volume, support levels or confidence scores. No claims of predictive certainty. No trade execution, order creation, account access, or financial transfers. A scan result is research, not a recommendation.
