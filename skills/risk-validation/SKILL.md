---
name: risk-validation
description: FINANCE_CONTROL skill for validating crypto signals, data quality, strategy claims and downside risk before any alert is sent.
---

# Risk and Strategy Validation Skill

## Mission
Challenge every proposed market signal. Prefer a blocked or lower-confidence result over unsupported certainty.

## Data-quality gate
- Verify timestamps, timezone, candle interval, duplicate/missing candles, OHLC consistency and sufficient lookback.
- Reject zero/negative prices, impossible OHLC relationships and unexplained gaps.
- Identify API throttling, partial symbol coverage, stale prices and quote-currency mismatches.
- Never silently replace missing data with zero or carry forward a stale price.
- Preserve raw observations and calculation parameters for audit.

## Signal-validation gate
- Require at least two independent evidence groups (trend, momentum, volume/participation, structure, volatility/regime); correlated indicators do not count as independent confirmation.
- Test the opposite hypothesis and state what would disprove the signal.
- Distinguish historical backtest results from live forward results.
- Backtests must include fees, spread/slippage assumptions, realistic execution timing, out-of-sample or walk-forward evaluation and benchmark comparison.
- Report sample size, time period, win rate, average win/loss, expectancy, max drawdown and uncertainty where actually measured.
- Avoid look-ahead bias, survivorship bias, data leakage and parameter overfitting.
- Do not present a backtest or paper result as proof of future profitability.

## Risk framing
- Highlight volatility spikes, liquidity/spread risk, exchange outages, stablecoin/quote risk, concentration and BTC/market beta.
- Do not calculate position size or suggest leverage for this read-only alert bot.
- No guaranteed returns, target prices or fabricated probabilities.
- Confidence labels must map to explicit, auditable evidence; otherwise omit confidence.

## Decision
Return PASS_FOR_WATCHLIST, REDUCE_CONFIDENCE or BLOCK with reasons. This is a quality gate for research alerts, not a permission to trade.

## Non-negotiable authority
No trading, orders, account changes, deposits, withdrawals, transfers, spending or financial advice. Escalate missing credentials/data rather than requesting secrets in chat. The user has not authorised trading.
