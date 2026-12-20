# Crypto alert implementation status

## Approved behaviour

ULTRON is a read-only crypto research and alerting system. It must not connect to private wallet endpoints or perform trades, orders, deposits, withdrawals, transfers, leverage, account changes or token claims.

### Alert streams

1. **Media-backed pre-launch watch** — only newly announced projects with substantive coverage by credible independent media and primary-source confirmation of a future launch/listing/TGE. A pre-launch alert must be sent only when the event time is confirmed and the system detects it before the event. Sponsored content and rumours must be labelled.
2. **Developing candle move** — separate upward and downward warnings based on fresh live data, relative volume/trade-rate acceleration, volatility and price structure. These are early-warning conditions, not predictions.
3. **Speculative research** — only new launches meeting the media gate. Include liquidity, contract, tokenomics, unlocks, holder concentration, security, and exitability checks.
4. **Existing portfolio** — keep the user's screenshot-derived watchlist separate from market discovery. Do not infer position sizes, exchange, leverage or balances from the screenshot.

## Slack destination

The user-approved private Slack channel is #crypto-alerts. Do not hardcode its channel ID in public source. For GitHub Actions delivery, use a Slack Incoming Webhook URL stored as the repository secret SLACK_WEBHOOK_URL. Never commit the webhook URL or any token.

## Implementation prerequisites / blockers

- The current Coinbase scanner uses public spot market endpoints and computes 24-hour movement from hourly candles. It is not a live intrabar spike detector, does not scan media/pre-launch events, and does not represent the user's wallet provider.
- The user's wallet/exchange provider is not yet positively identified. Do not assume Coinbase or request private API credentials.
- A candle early-warning implementation requires a fresh ticker/trade stream and partial-candle or order-book data where available, calibrated thresholds, replay tests, deduplication and cooldowns.
- Media monitoring requires named RSS/API sources, primary-source launch verification, event-time normalization and sponsored-content detection.
- Slack delivery requires SLACK_WEBHOOK_URL; no webhook secret has been supplied or configured.
- Scheduled workflow must remain disabled until the data sources, secret, alert thresholds, tests and failure handling are verified.

## Release gate

Status remains **NOT VERIFIED / AWAITING CONFIGURATION** until:
- unit tests cover stale/partial/malformed data, false positives, deduplication and timezones;
- a dry-run report is produced from live public data;
- Slack delivery is verified in #crypto-alerts;
- pre-launch alerts are shown to arrive before a source-confirmed event in a replay or controlled test;
- candle alerts are replay-tested and clearly distinguish WATCH, DEVELOPING MOVE and CONFIRMED MOVE.

No alert is a buy/sell instruction. The user makes every decision independently.