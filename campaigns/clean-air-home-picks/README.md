# Clean Air Home Picks — ULTRON affiliate operation

A separate, single-product TikTok Shop affiliate campaign for the Shark NeverChange5 Air Purifier.

## Commercial model

- User-reported commission: £4 per attributed sale. This remains unverified until TikTok Shop reports and confirms it.
- Customer checkout, payment and fulfilment remain with TikTok Shop / the seller.
- This operation does not hold stock, collect customer payments, or arrange delivery.
- The source TikTok video URL is recorded in `config.json`. The affiliate product URL is deliberately unset until supplied and verified.

## Current status

`PREPARATION_ONLY` — no TikTok Shop reporting integration, affiliate product link, or live publishing connection has been verified for this campaign.

## Safety boundary

This module only records manually verified metrics and creates summaries. It contains no publishing, spending, checkout, refund, order-placement, or account-mutation functions. Those actions remain disabled and require explicit user approval before any future implementation or execution.

## Ledger events

Supported events: `content_view`, `link_click`, `product_visit`, `order_attributed`, `commission_pending`, `commission_approved`, `commission_paid`, `order_cancelled`, `commission_reversed`.

Only `commission_paid` is included in cash received. Each event should include an evidence reference (for example, a TikTok Shop report export or screenshot identifier); do not enter estimated figures as confirmed results. Avoid recording customer personal data.

## Run tests

From this directory, run `python -m pytest -q` (pytest required for development only).
