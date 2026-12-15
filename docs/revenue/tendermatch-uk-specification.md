# TenderMatch UK — ULTRON Revenue Stream Specification

Status: DESIGN READY / AUTOMATION NOT YET VERIFIED
Owner: ULTRON
Commercial model: recurring business intelligence subscription
Initial geography: Scotland first, then UK-wide
Upfront cost ceiling: £0

## 1. Product

TenderMatch UK finds public-sector contract notices and turns them into concise, evidence-linked opportunity briefs for small UK suppliers. It is an information and opportunity-matching service, not a bid-writing agency and not a promise of contract wins.

Customer receives:
- matched live opportunities and source links;
- buyer, location, category, estimated value where published, deadline and submission route;
- eligibility and mandatory-requirement checklist;
- fit score with explicit reasons and unknowns;
- deadline reminders and status changes;
- weekly digest.

## 2. Pricing hypothesis (must be tested)

- Free sample: 3 sourced opportunities, one time.
- Starter: £19/month, weekly digest, up to 10 matched notices.
- Pro: £49/month, twice-weekly digest, up to 30 matched notices and short fit notes.
No customer is charged until the service has been tested, the offer is approved, and payment and fulfilment are working. Do not promise volume or outcomes before measuring them.

## 3. Public source list

- Public Contracts Scotland: https://www.publiccontractsscotland.gov.uk/
- Find a Tender: https://www.find-tender.service.gov.uk/
- Contracts Finder: https://www.gov.uk/contracts-finder
- Sell2Wales: https://www.sell2wales.gov.wales/
- eTendersNI: https://etendersni.gov.uk/
Use official public pages, permitted feeds/APIs, and supplier alerts. Respect terms, robots rules, rate limits and access controls. No login bypass, scraping behind access controls, or bulk personal-data collection.

## 4. Customer segments

Start with one narrow test cohort: small Scottish cleaning, facilities, grounds-maintenance and property-maintenance suppliers. Expand only after evidence of demand. Exclude sectors where the team cannot reliably assess mandatory qualifications, insurance, certifications or safeguarding requirements.

## 5. Four-agent operating model

REVENUE / Growth:
- Identify public business directories and supplier organisations that openly advertise relevant services.
- Build a prospect qualification list with company name, public business URL, service category, geography, and evidence of fit.
- Research demand and competitor pricing.
- Do not contact prospects or send marketing without human approval and legal screening.

OPERATIONS:
- Monitor official procurement sources and permitted alerts.
- Deduplicate notices; extract deadlines, buyer, CPV/category, region, value, eligibility and source URL.
- Create a structured opportunity record and flag missing/ambiguous fields.
- Recheck live status before every digest.

COMMERCE:
- Create a plain landing-page draft and sample report.
- Prepare onboarding profile questions and a customer delivery format.
- No public deployment, domain purchase, paid hosting or account changes without approval.

FINANCE_CONTROL:
- Independently verify source links, deadlines, eligibility and pricing assumptions.
- Calculate delivery time per customer and gross margin.
- Audit privacy, terms, marketing consent and subscription cancellation wording.
- Reject any opportunity brief with unsupported claims or missing primary source.

## 6. Matching and quality rules

Score each notice 0–100:
- geography fit: 20
- service/category fit: 25
- supplier size/value fit: 15
- deadline runway: 15
- eligibility clarity: 15
- evidence quality: 10

A score is a prioritisation aid, not a probability of winning. A notice is not customer-ready unless the primary source is live, the deadline is checked, and key eligibility criteria are extracted. Mark unknowns as UNKNOWN; never invent values. Never infer that a company qualifies without evidence.

## 7. Daily operating cycle

1. Collect new/updated notices from approved public sources.
2. Deduplicate by notice identifier and source URL.
3. Validate primary source and deadline.
4. Match against each customer's approved supplier profile.
5. Generate a digest and internal QA report.
6. Human reviews the first 10 customer-facing digests and every ambiguous/high-risk match.
7. Deliver only to opted-in/paid customers after payment and fulfilment are tested.
8. Log delivery evidence, corrections, unsubscribes and source failures.

## 8. Free-first technical approach

Phase 1 is manual and evidence-led: public portals, GitHub issue queue, structured JSON/CSV and Markdown reports. Reuse existing ULTRON runtime only after its scheduled workers are proven to run and AI processing is confirmed. Do not add paid APIs, hosting, email services, scraping services or credits. A free-tier tool is not assumed to be unlimited or production-safe.

## 9. Revenue validation gates

Gate A — Data: 20 current, verified notices across the target categories.
Gate B — Utility: 5 sample briefs reviewed for accuracy by a human.
Gate C — Demand: 10 relevant businesses identified; 3 ask to see a sample; at least 1 expresses willingness to pay.
Gate D — Paid pilot: one customer explicitly agrees to price and terms; payment received through an already-approved payment route; no money spent before receipt.
Gate E — Fulfilment: digest delivered, receipt/confirmation captured, correction process available.
Gate F — Recurrence: customer renews or confirms continued value. Only then automate further.

## 10. Hard controls

- No spending, paid subscription, paid API, hosting upgrade, ads, refunds, transfers, loans or supplier purchases.
- No sending emails, DMs, calls, bids, tenders, applications, quotes or binding commitments without explicit user approval.
- No handling customer credentials or sensitive personal data.
- No guarantee of contract awards, revenue, eligibility or tender success.
- No copying restricted tender documents or republishing material beyond permitted use.
- Stop if source terms, data rights, deadline or eligibility are unclear.

## 11. Evidence ledger

For every notice store: source portal, notice ID, primary URL, retrieval date/time, status, deadline, buyer, title, category, geography, published value (or UNKNOWN), eligibility summary, extracted evidence, reviewer, last recheck and correction history.

For every customer store only necessary business profile fields, consent/contract status, subscription status, delivery log and support history. Follow applicable UK data-protection and electronic-marketing rules.

## 12. Current success definition

READY: specification and source map exist.
RUNNING: scheduled collector demonstrably executes.
VERIFIED: sample notices checked against primary sources.
LIVE: customer offer is approved and accessible.
MEASURED: delivery accuracy, time per digest, conversion and retention are recorded.
REVENUE VERIFIED: a customer payment and completed delivery are evidenced.

Do not claim agents are active merely because GitHub issues or workflow runs exist.
