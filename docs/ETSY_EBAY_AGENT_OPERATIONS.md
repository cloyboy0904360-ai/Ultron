# Etsy and eBay Agent Operations — Read-Only Phase

## Scope

This runtime operation is restricted to the connected Etsy shop **Recovery369** and eBay seller **children369** on **EBAY_GB**. It runs as the COMMERCE core agent and retrieves account identity, active/published listing counts, and recent order/receipt state.

The operation is read-only. It does not publish or edit listings, send messages, create shipments, mark orders shipped, issue refunds, change payouts, buy postage, or change account settings.

## Queue task

Create a trusted GitHub issue in this repository, apply exactly one COMMERCE capability label (for example `agent:ops`) and `status:ready`, and include:

```ultron-task
{
  "operation": "marketplace_snapshot",
  "input": {}
}
```

The scheduled COMMERCE worker or an eligible labelled issue run will execute one bounded task. Evidence is recorded in the issue comment. A successful API read is not proof of an AI model autonomously making decisions; the adapter is a deterministic read-only integration.

## Required repository configuration

Configure these values in the repository's GitHub Actions settings. Never put credentials in issue bodies, source code, workflow files, logs, or this document.

| Name | GitHub setting | Purpose |
| --- | --- | --- |
| `ETSY_API_KEY` | Actions secret | Etsy API keystring and shared secret in Etsy's required `keystring:shared_secret` format |
| `ETSY_ACCESS_TOKEN` | Actions secret | OAuth access token for the approved Etsy seller app |
| `ETSY_SHOP_ID` | Actions variable | Numeric shop ID for Recovery369 (69137371) |
| `EBAY_ACCESS_TOKEN` | Actions secret | eBay OAuth user access token |
| `EBAY_MARKETPLACE_ID` | Workflow constant | Fixed to EBAY_GB |

Etsy requires the API key header and OAuth scopes appropriate to the read operations, including `shops_r`, `listings_r`, and `transactions_r`. eBay requires an OAuth user token with the read-only scopes required by the Identity, Inventory and Fulfillment APIs (including `commerce.identity.readonly`, `sell.inventory.readonly`, and `sell.fulfillment.readonly`). Tokens must be valid at run time; token refresh is not implemented in this phase.

## Read operations

### Etsy
- `GET /v3/application/users/me`
- `GET /v3/application/shops/{shop_id}`
- `GET /v3/application/shops/{shop_id}/listings/active`
- `GET /v3/application/shops/{shop_id}/receipts`

### eBay
- `GET /commerce/identity/v1/user/`
- `GET /sell/inventory/v1/offer`
- `GET /sell/fulfillment/v1/order`

Only the first 100 offers, orders, listings and receipts are returned in detail. API-reported totals and partial-page flags are retained; the adapter does not claim complete history when more pages exist. Buyer names, addresses, emails and other direct personal data are not copied into the task evidence.

## Current release state

**NOT VERIFIED — credentials and GitHub Actions execution must be checked.** The ChatGPT-connected Etsy and eBay reporting tools can read live accounts, but their OAuth tokens are not automatically available to GitHub Actions. This adapter requires separately configured repository secrets. No production credential has been copied or created by this change.

The live API integration is accepted only after:
1. All four required secrets/variables are configured securely.
2. A COMMERCE `marketplace_snapshot` task completes against both live accounts.
3. Returned account identities match Recovery369 and children369.
4. The evidence shows live source markers and read-only behavior.
5. A second run confirms repeatability and no external side effects.

No 95% autonomy or production-live claim is permitted from unit tests alone.
