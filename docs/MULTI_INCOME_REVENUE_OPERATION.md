# ULTRON Multi-Income Revenue Operation

**Status:** READY FOR CONTROLLED IMPLEMENTATION — not a live commercial service  
**Owner:** ULTRON CORE  
**Operating rule:** One revenue opportunity → complete → launch → get paid → deliver → stabilise → automate → next.  
**Initial budget:** £0 upfront. No paid software, advertising, supplier pre-funding or customer-funded commitments.

## 1. Objective

Use the existing ULTRON four-agent runtime and its sixteen retained specialist capabilities to create several possible income streams without running several unverified launches at once.

The first measurable objective is one paying business customer, one settled payment, and one completed, evidenced delivery.

## 2. Revenue engines and sequencing

### Engine A — Business Automation Audit (first priority)

- Initial offer: Business Automation Audit, draft price £149.99.
- Target buyer: small UK businesses with repetitive admin, missed enquiries, manual follow-up or fragmented e-commerce processes.
- Deliverable: a concise audit of the current enquiry-to-sale workflow, an evidence-based list of automation opportunities, a prioritised low-cost implementation roadmap, and a short handover.
- Acceptance evidence: agreed scope, customer approval, settled payment, completed audit, delivery confirmation and customer feedback.
- No claim of guaranteed revenue, savings or performance. Findings must be supported by evidence supplied or authorised by the customer.
- No prospect outreach or customer messages until the user approves the exact recipient, content and channel.

### Engine B — Automation implementation and managed services

Only offer after an audit identifies a specific, deliverable requirement and the customer approves a written scope.

Possible services:
- Lead capture and enquiry triage.
- Draft-only follow-up workflows.
- Customer service knowledge and chatbot setup.
- Shopify/eBay catalogue administration and listing quality checks.
- SEO research and content preparation.
- Monthly workflow health checks and reporting.

Pricing is quote-based until scope, delivery effort, platform access, third-party costs and acceptance criteria are checked. No subscription or recurring commitment is activated without explicit customer and user approval.

### Engine C — Reusable digital products and subscription platform

Build only after a service has been delivered successfully and repeated demand is evidenced.

Possible products:
- Business workflow templates.
- Lead follow-up and customer service playbooks.
- E-commerce operating checklists.
- Reusable automation blueprints.
- A customer-facing ULTRON service, only after security, access control, reliability, support and unit economics are verified.

No paid platform launch or subscription billing until the user approves the product, price, terms and payment configuration.

## 3. Four-agent responsibility map

ULTRON CORE is the coordinator, approval gate and shared status authority; it is not a fifth worker.

| Core agent | Retained capabilities | Revenue-operation responsibilities |
|---|---|---|
| REVENUE | NOVA, SALES, SEO, GROWTH, CUSTOMER | Research buyer problems; qualify opportunities; prepare offer and proposal drafts; research keywords; prepare follow-up drafts; track the sales funnel. |
| COMMERCE | PRODUCT, SOURCING, PRICING, PIXEL, OPS | Package service deliverables; check platform/product fit; verify supplier or platform evidence where relevant; calculate costs and contribution; prepare visual and listing drafts. |
| OPERATIONS | FORGE, PM, AUTOMATION | Maintain the runtime; break delivery into tasks; prepare and test workflows; document handovers; monitor failures and recovery. |
| FINANCE_CONTROL | FINANCE, GUARDIAN, ANALYTICS | Check approval gates; reconcile settled receipts and costs; calculate contribution; maintain evidence and KPI reporting; block unsafe or unsupported actions. |

The sixteen legacy names are capabilities within four core workers, not sixteen separately verified always-on agents.

## 4. First-customer workflow

1. REVENUE researches one narrow customer segment and identifies observable workflow problems.
2. REVENUE prepares a prospect evidence record and a draft, non-sent introduction.
3. GUARDIAN checks that the proposed contact method, data source and use are appropriate.
4. ULTRON CORE presents the prospect, evidence, draft and proposed next step for user approval.
5. No contact is made until the user approves the exact action.
6. If the prospect responds, REVENUE prepares a reply draft; the user approves any sending.
7. Scope, deliverables, price, timescale, data access and acceptance criteria are agreed before work begins.
8. FINANCE_CONTROL verifies the correct payment account and settled funds before paid delivery begins. Do not assume an existing Stripe profile is the correct account.
9. OPERATIONS coordinates delivery; COMMERCE checks the deliverable; FINANCE_CONTROL reconciles the payment and direct costs.
10. The user confirms delivery. Only then may the opportunity be marked complete and used as a repeatable case study, with customer permission.

## 5. Measurement

### First milestone

- Paying customers: 1
- Settled customer payments: 1
- Initial audit revenue target: £149.99 gross
- Completed audit deliveries: 1
- Customer acceptance evidence: required
- Delivery costs and fees: recorded
- Net contribution: calculated from verified figures, not estimated as cash collected

### Funnel and operating metrics

Track each separately:
- Prospects researched.
- Prospects with verified business fit.
- Drafts awaiting approval.
- Approved contacts.
- Replies received.
- Qualified opportunities.
- Proposals issued with approval.
- Customer approvals.
- Payments initiated.
- Payments settled.
- Deliveries completed and accepted.
- Gross cash collected.
- Refunds, fees and direct costs.
- Net contribution.
- Repeat or recurring revenue actually collected.

A draft, click, order, invoice, payment intent or unsettled balance is not revenue. Count cash only when the payment provider confirms settlement.

## 6. Mandatory controls

- £0 upfront spend; no paid tools, subscriptions, advertising or credits.
- No spending, transfers, refunds, loans, purchases or binding commitments without explicit approval.
- No customer messages, prospect outreach, campaigns or publication without approval of the exact action.
- No live payment processing, payment-link creation, account changes or customer billing without approval.
- No supplier order, stock purchase, dispatch or fulfilment without approval and verified customer funds, stock, supplier terms and delivery evidence.
- No product, price, listing, store or account changes without approval.
- Never expose, request or write secrets, API keys, passwords or access tokens into issues, logs or documents.
- Keep Scottish Pride Shopify excluded. Tiny Harbour is the in-scope Shopify store. Treat eBay and Stripe as separate integrations; verify access and account identity read-only before any use.
- Use minimum necessary customer data, retain evidence only for the agreed purpose, and follow applicable privacy and marketing rules.
- Mark every untested connection or action NOT VERIFIED. Never infer production readiness from a heartbeat.

## 7. Status and release gates

Use only: READY, RUNNING, VERIFIED, BLOCKED, AWAITING APPROVAL, FAILED, PAUSED, NOT VERIFIED, ACCESS UNAVAILABLE.

Every deliverable follows:

CORRECT → COMPLETE → CONNECTED → WORKING → LIVE → MEASURED → EVIDENCE CAPTURED

The first service may be called LIVE only after the customer has approved the scope and contact, the correct payment route is verified, and the delivery process is ready. The first opportunity is COMPLETE only after settled payment, completed delivery and acceptance evidence are recorded.

## 8. Current platform evidence snapshot

As checked on 13 December 2026:
- Make scenario **ULTRON — Central Agent Heartbeat** is active in the newer Make account.
- Four automatic executions succeeded and four records were captured in the **ULTRON Agent Heartbeats** data store.
- The latest four check-ins reported REVENUE = COMPLETED, OPERATIONS = COMPLETED, FINANCE_CONTROL = COMPLETED and COMMERCE = BLOCKED. The COMMERCE result came from an intentional internal product-quality smoke test with an empty evidence list; the handler correctly listed six missing evidence fields and set `listing_ready = false`. This is an expected safety-gate result, not proof of a runtime outage.
- These records verify four core-worker check-ins only. They do not prove all sixteen capabilities are individually running, that every business integration works, or that a revenue service is live.
- Shopify, eBay, Stripe, prospecting, customer communications and fulfilment must each be verified independently before use.

## 9. Immediate implementation backlog

1. Diagnose and clear the COMMERCE heartbeat blocker; preserve evidence.
2. Verify the four-agent queue, lease recovery, scheduled execution and evidence capture.
3. Create the audit delivery checklist and customer-facing scope template.
4. Verify approved Tiny Harbour, eBay and Stripe connections read-only; keep Scottish Pride Shopify excluded.
5. Prepare one evidence-led prospect shortlist and one introduction draft; do not send.
6. Present the first prospect and draft for user approval.
7. Complete the first paid audit only after the customer scope, payment settlement and delivery gates pass.
8. Do not start Engines B or C until Engine A has a completed, accepted delivery and its costs and contribution are measured.
