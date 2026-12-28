# Active Five-Stream Portfolio

**Snapshot:** 2026-12-28  
**Scope owner:** Repository owner  
**Operating constraint:** £0 upfront; free tiers only; no purchases, subscriptions, paid credits, pre-funding or plan upgrades without explicit approval.

This document is the active mission scope. Only the five streams below are in scope. Any legacy business, product or integration not listed here is excluded unless the owner explicitly reactivates it.

## Portfolio scorecard

| Stream | Offer / objective | Current status | Evidence required to advance |
|---|---|---|---|
| AIRWISE UK | Shark NeverChange5 affiliate promotion | BLOCKED / NOT VERIFIED | Current TikTok Shop price and commission; settlement evidence; correct brand/channel connection; approved content and compliant disclosure |
| Trucks AI | AI and the future of UK trucking content | NOT STARTED / NOT VERIFIED | First finished video, verified YouTube connection, approved title/description and first published upload |
| AIRWISE Agency | SME missed-enquiry, quote-follow-up and workflow automation services | NOT VALIDATED | One clear offer, working demo, qualified buyer conversations, accepted pilot and collected payment |
| BuilderFlow AI | Construction-business workflow automation | NOT STARTED / NOT VERIFIED | One narrow working demo, target customer validation, approved pilot and collected payment |
| Remote employment | Remote roles and paid research opportunities | RESEARCH ONLY / NOT VERIFIED | Verified eligibility, application evidence, interview/contract and settled payout |

## Revenue recognition

A research result, generated video, GitHub commit, successful workflow run, job listing or draft proposal is not revenue. Revenue is counted only when a customer/employer/platform payout is independently evidenced and reconciled in the finance ledger.

The repository finance ledger currently contains no independently reconciled settled revenue. Any owner-reported sale or commission remains unverified until a platform settlement/payout record is reconciled.

## Stream-specific controls

### AIRWISE UK
- Keep the Shark NeverChange5 listing as the single active product focus.
- Recheck the live TikTok Shop price, commission and exact product model immediately before publishing.
- Do not reuse old product-model claims, links or captions without matching them to the current listing.
- Use only the approved AIRWISE brand identity and owner-authorized social accounts.
- Require a compliant affiliate disclosure, accurate product claims, clear CTA and verified product destination.
- Do not activate high-frequency scheduling until the correct accounts, content quality and reporting path are verified.

### Trucks AI
- Keep the channel focused on AI and the future of UK trucking.
- A channel existing is not evidence of a publishing pipeline.
- Require an approved video, title, description, disclosure where relevant, and verified YouTube upload route before publishing.

### AIRWISE Agency
- Separate B2B agency prospects from research-panel and gig-work opportunities.
- Validate the missed-enquiry/quote-follow-up offer with real target businesses before outreach or commitments.
- Track qualification, contact, proposal, pilot, delivery, invoice and payment as separate evidenced stages.

### BuilderFlow AI
- Keep the construction-workflow offer separate from AIRWISE Agency.
- Start with one demonstrable workflow and one defined customer segment.
- No customer, pilot or revenue status may be claimed without evidence.

### Remote employment
- Separate employment vacancies from paid research panels, user testing and gig tasks.
- Verify employer, pay basis, closing date, eligibility and professional-registration requirements from the source.
- Do not submit applications or disclose personal information without owner approval.
- Record completed work and settled payouts separately from advertised pay.

## Shared operating model

- ULTRON CORE coordinates four bounded workers: REVENUE, COMMERCE, OPERATIONS and FINANCE_CONTROL.
- Runtime routing is defined by `.github/workflows/agent-runtime.yml`; `agent:ops` maps to OPERATIONS.
- The scheduled heartbeat is currently disabled. The latest inspected scheduled run had four IDLE workers and processed zero tasks. Do not describe the five streams as autonomously operated.
- No live LLM provider/model and usage evidence are verified. The 7,000-credit provider/measurement remains unresolved.
- The durable execution ledger, shared protocol and employment vault remain draft changes pending independent review and integration.
- No production Supabase migration has been applied.
- Publishing, external outreach, applications, spending, payments, contracts, account connections and sensitive disclosures remain behind explicit approval gates.

## Stage gates

Each stream progresses independently through:

`RESEARCH → VALIDATE → BUILD → TEST → APPROVE → LAUNCH → GET PAID → STABILISE → AUTOMATE`

Do not skip a stage. Do not mark a stage complete without evidence. A blocker in one stream must not be hidden by a successful run in another stream.

## Current next priorities

1. Restore AIRWISE distribution integrity and verify product/settlement facts before the next publication.
2. Build and validate one free-tier demo for AIRWISE Agency and one for BuilderFlow; keep research-panel records in Remote Employment.
3. Repair ULTRON provider, queue, persistence, monitoring, recovery and approval gates before enabling the scheduled heartbeat.
