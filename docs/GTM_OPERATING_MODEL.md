# ULTRON Unified Go-To-Market Operating Model

## Purpose

This document connects the existing market-intelligence collector, Revenue Opportunity Lab, four-agent task network and evidence-gated GTM lifecycle. It is an extension of ULTRON, not a separate automation project.

## One operating loop

1. **Discover** — collect public market signals and candidate revenue routes. Keep source URLs and check dates.
2. **Qualify** — identify the target buyer or participant, the problem, eligibility, buying or payout conditions, delivery requirements and risks.
3. **Prepare** — draft the offer, content, customer acquisition route and measurable success criteria.
4. **Approve** — use the standing AIRWISE UK authorisation for routine compliant publishing on approved channels. Spending is authorised only from cleared business receipts and only within the 50% reinvestment allocation. New subscriptions, recurring commitments, borrowing, personal funds and material commitments remain blocked pending separate approval.
5. **Execute** — perform only the specifically approved action and retain its evidence.
6. **Measure** — record clicks, enquiries, accepted work, conversions, fees, refunds and settled receipts separately.
7. **Improve** — use verified results to reprioritise the next cycle.

## Four-agent ownership

| Core agent | GTM responsibilities | Output |
| --- | --- | --- |
| REVENUE | Market opportunities, buyer discovery, qualification, acquisition strategy, offer and outreach drafts | Source-linked opportunity and lead evidence; drafts only |
| COMMERCE | Product fit, affiliate conditions, price, commission, supplier and fulfilment evidence | Commercial readiness and contribution checks |
| OPERATIONS | Task orchestration, GitHub Skills, automation, integration health, tests, failure recovery | Reproducible workflow and run evidence |
| FINANCE_CONTROL | Costs, fees, margins, settlement, refunds, financial controls | Reconciled financial evidence |

ULTRON CORE coordinates the queue and approval boundaries; it is not a worker identity.

## Existing system components

- `ultron/market_intelligence.py` and `.github/workflows/market-intelligence.yml`: public technology-signal collection and report artifacts.
- `ultron/revenue_opportunities.py` and `.github/workflows/revenue-opportunity-lab.yml`: ranked revenue hypotheses and validation warnings.
- `ultron/agents.py`, `ultron/worker.py`, and `ultron/github_queue.py`: deterministic four-agent issue processing.
- `ultron/gtm_pipeline.py`: source-traceable GTM record model and guarded lifecycle transitions.\n- `ultron/finance_controls.py`: 50/50 cleared-receipt allocation, reinvestment balance enforcement, approved-channel publishing authorisation and JSON audit ledger.
- GitHub Issues: bounded task queue and run evidence; task JSON remains the executable contract.

## GTM lifecycle and evidence

The GTM record stages are:

`RESEARCH → QUALIFIED → OFFER_DRAFTED → AWAITING_APPROVAL → APPROVED_TO_CONTACT → CONTACTED → WON`

A record may move to `LOST` from any active stage. WON and LOST are terminal.

Each research record requires a dated HTTPS source, a concise evidence note and a next action. Contact cannot be recorded until an approval reference exists. A WON outcome requires positive settled revenue in integer pence and a settlement evidence reference. An enquiry, verbal interest, invoice, payment link, view, click or application is not settled revenue.

## Required operating measures

- Research: new candidates, source freshness, evidence completeness and rejection reasons.
- Acquisition: qualified prospects, approved drafts, approved contacts and response outcomes.
- Marketing: content prepared/published, attributable clicks, enquiries and conversion evidence.
- Delivery: accepted scope, delivery status, time spent, exceptions and customer acceptance.
- Finance: gross receipts, refunds, fees, direct costs and reconciled settled cash.
- Reliability: workflow runs, failures, retries, queue age, stale leases and evidence coverage.

Do not invent targets, lead counts, conversion rates or revenue. Show unavailable measures as NOT VERIFIED.

## Scope and controls

- Zero upfront spend before cleared revenue. Allocate each evidenced cleared business receipt 50% to reinvestment and 50% to retained funds. The reinvestment share is the only routine spending pool; never spend pending/projected income, retained funds, personal funds or borrowed money. Odd pennies are assigned to retained funds.\n- Routine compliant publishing is pre-authorised only on TikTok, YouTube, Instagram, Facebook and Google Business Profile under the AIRWISE UK identity, with platform rules and required affiliate disclosures observed. Publishing authorisation is not proof a post was actually published.
- Research and draft preparation may proceed autonomously where lawful and supported by public sources.
- No cold outreach, customer messaging, sign-up, accepting terms, paid subscription, recurring commitment, borrowing, use of personal funds, account changes, merge or production deployment without separate explicit approval. Routine compliant publishing within the approved channel list is the exception.
- No scraping or use of personal contact data without a documented lawful basis and channel-specific permission.
- Minimise personal data. Do not put credentials, payment details or sensitive personal information in issue bodies, agent prompts or logs.
- AI-generated analysis is advisory. Keep source evidence, distinguish fact from inference, and verify material claims.
- A successful unit test or GitHub Action is technical evidence only; it does not prove a live customer acquisition channel or revenue.

## Current acceptance boundary

The GTM lifecycle model is a deterministic library component. It is not yet a persistent CRM, live prospect database, independent LLM workforce, always-on service or external outreach integration. Those require separately tested storage, data-retention controls, connected-source verification and explicit activation approval.

## Next engineering gates

1. Pass CI and security checks for the lifecycle model.
2. Add tested persistence/reporting with personal-data minimisation.
3. Connect approved GTM operations to REVENUE issue tasks and evidence comments.
4. Verify scheduled market/revenue reports and task queue recovery.
5. Run a controlled dry-run through all four agents.
6. Review production and external-action gates separately; do not activate them implicitly.
