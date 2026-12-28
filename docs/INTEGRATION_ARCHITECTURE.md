# ULTRON Integration Architecture (Public Contract)

Status: ARCHITECTURE BASELINE — NOT PRODUCTION VERIFIED

The public `Ultron` repository contains only sanitised, reusable core code and interface contracts. The private `Ultron-2` repository is the operational control plane for credentials, approvals, task state, evidence, workflow configuration and financial controls.

## In-scope connector families
- GitHub Actions
- Zero-cost LLM providers (provider-by-provider approval and quota checks)
- Make workflow automation
- Stripe payment status/reconciliation (test mode first; guarded live operations)
- TikTok and TikTok Shop affiliate reporting, subject to account/API permissions
- YouTube
- Instagram and Facebook (Meta)
- Google Business Profile
- HeyGen, subject to verified no-cost access
- Slack
- Private persistent task/evidence storage

Shopify is explicitly out of scope and must not be added.

## Connector contract
Every connector should expose:
- capability and permission declaration
- preflight validation for credentials, account eligibility, quota and cost
- dry-run/read-only mode where available
- bounded execution with timeout and idempotency
- structured result with status, timestamps and evidence references
- safe error handling that never exposes credentials or sensitive payloads
- explicit approval requirement for external side effects

## Security boundary
Never commit API keys, OAuth tokens, webhook secrets, customer data, private logs, or financial account data to this public repository. Do not place private configuration or operational state in public issues or CI logs.

## Completion definition
A connector is VERIFIED only after unit tests, authenticated connection checks, sandbox/dry-run functional tests, negative/approval-gate tests, and recorded evidence pass. Configuration or scaffold code alone is NOT VERIFIED.

## Cost and approval policy
Free tiers only by default. No paid plans, credits, metered usage, top-ups or paid fallbacks without explicit owner approval. Payment actions, external publishing, refunds, payouts, outbound communications and destructive actions remain approval-gated.
