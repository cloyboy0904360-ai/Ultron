---
name: candle-move-early-warning
description: Monitor crypto markets for early evidence of unusually large upward or downward candle moves and send evidence-based alerts without claiming to predict spikes.
---

# Candle Move Early Warning

## Mission
Detect conditions associated with unusually large upward or downward moves early enough to be useful. The system cannot know that a candle is about to spike; describe alerts as developing-move warnings, not predictions or guarantees.

## Data requirements
- Record venue, product ID, quote currency, candle interval, source timestamp and retrieval timestamp.
- Use live trades/ticker and order-book snapshots where the provider offers reliable public endpoints; otherwise clearly state that only candle data is available.
- Compare current partial candle with historical candles of the same interval. Never compare partial candles to completed candles without marking the difference.
- Require adequate lookback and reject stale, missing, duplicated or malformed observations.
- Track source failures, rate limits and delayed data. Never silently treat missing data as zero.

## Upward early-warning features
Assess combinations of:
- Relative volume acceleration versus the same time-of-day/interval baseline.
- Fast price change and trade-rate acceleration.
- Price approaching or crossing a recent range high / resistance.
- Volatility expansion after a compression period.
- Bid/ask depth imbalance and spread changes, only if trustworthy order-book data exists.
- Multi-timeframe alignment and broader market/BTC context.

## Downward early-warning features
Assess combinations of:
- Relative sell-volume and trade-rate acceleration.
- Price approaching or breaking a recent range low / support.
- Expanding downside volatility and weakening rebounds.
- Bid depth withdrawal, spread widening or order-book imbalance, only if trustworthy data exists.
- Multi-timeframe deterioration and broader market/BTC context.

## Alert levels
- WATCH: one early feature appears; no claim of an imminent move.
- DEVELOPING UPWARD MOVE: at least two independent feature groups agree and data is fresh.
- DEVELOPING DOWNWARD MOVE: at least two independent feature groups agree and data is fresh.
- CONFIRMED LARGE MOVE: a predefined threshold is already crossed; this is a retrospective detection, not advance warning.
- INSUFFICIENT DATA: stale or incomplete inputs.

Do not count correlated measures (e.g. price ROC and candle body size) as independent evidence. Define thresholds per asset and interval from historical distributions; do not use one arbitrary percentage for every coin. Calibrate false-positive rates and alert latency using replay/backtesting before enabling live notifications.

## Alert payload
EARLY MOVE WATCH — NOT A PREDICTION
Asset / venue / product
Direction: UPWARD / DOWNWARD
Candle interval and whether candle is partial or closed
Observed price and timestamp
Relative volume and baseline window
Price/trade-rate acceleration
Range level being approached or broken
Volatility state
Order-book evidence (or NOT AVAILABLE)
BTC / market context
Independent signals agreeing
Counter-signals and invalidation
Data freshness and coverage
Classification and reasons
Source and checked-at timestamp

## Notification controls
Deduplicate repeated alerts by asset, direction and interval. Apply cooldowns and escalation only when evidence materially changes. Provide both upward and downward alerts. Never send an alert based only on a single wick, one trade, a social post or stale data.

## Safety
Read-only market monitoring only. No trading, order creation, account access, deposits, withdrawals, transfers, leverage or automated allocation. Do not tell the user to buy or sell. A developing-move alert may be wrong; explain false-positive risk.
