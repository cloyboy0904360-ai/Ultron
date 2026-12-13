# ULTRON integration status

Last checked: 2026-12-13

This document records connection state only. A connected account is not proof of a working end-to-end workflow.

| Platform | Connection state | Verified capability | Remaining blocker |
|---|---|---|---|
| GitHub | ACTIVE through Composio | Repository, branch, issue, pull request and Actions access | Controller workflow still awaits merge to the default branch and a real runtime cycle |
| Shopify — Tiny Harbour | ACTIVE through Composio custom connector | Account authorisation confirmed | Product, inventory and order sync not yet runtime-tested |
| Stripe — ULTRON Stripe | ACTIVE through Composio | Account authorisation confirmed | Read-only financial reconciliation not yet runtime-tested; no payment writes enabled |
| Make — ULTRON heartbeat receiver | ACTIVE; existing webhook receiver and Data Store found | Free plan: 1,000 operations/month, 0 used; secret `ULTRON_HEARTBEAT_URL` is configured and its name verified | No successful execution or Data Store record yet; first live controller cycle is still required |
| eBay — Scottish Pride 369 | NOT VERIFIED through Composio | Direct Frooition connection is active on its Toolkit Free plan; 77 active listings are present in its cache | Confirm that the connected Frooition seller account is Scottish Pride 369 before using it; Composio search did not surface a usable `custom_ebay` toolkit |
| ULTRON Composio runtime | NOT VERIFIED | ChatGPT Composio connections are active for GitHub, Tiny Harbour and Stripe | The GitHub Actions runtime still needs its own approved Composio credentials/tool connection if it is to call Composio independently |

## Safety and cost boundaries

- No paid OpenWebNinja/GetAnyAPI eBay requests were made.
- No Frooition credits were spent.
- Make reports a free allowance of 1,000 operations/month and 0 used. The scenario has three modules; the controller sends a heartbeat at most once every six hours, estimated at about 360 module operations/month, leaving room under the free allowance.
- The encrypted GitHub Actions secret `ULTRON_HEARTBEAT_URL` is configured and its presence was verified without reading its value.
- No successful Make webhook execution has been verified yet; the scenario still reports zero executions and zero Data Store records. The first real controller run after default-branch activation must verify it.
- No payments, transfers, refunds, supplier orders, listing publications, customer messages or dispatch actions were performed.
- The public shared ledger stores only allowlisted non-sensitive operational metadata. Do not put customer personal data, credentials, payment details or private messages in it.
- The Scottish Pride Shopify store is explicitly excluded. The eBay seller account remains in scope once its identity is confirmed.

## Next activation steps

1. Review and merge the controller PR through the approved branch path to the default branch.
2. Verify one real controller run, one Make heartbeat execution and one Data Store record before marking the loop WORKING.
3. Confirm the Frooition account is Scottish Pride 369 before any eBay operations.
4. Configure the ULTRON runtime's Composio authorisation without putting API keys or tokens in source control.
