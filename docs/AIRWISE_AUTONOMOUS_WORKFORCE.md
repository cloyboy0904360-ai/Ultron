# AIRWISE UK — Autonomous Marketing Workforce Specification

**Status: WORKER IMPLEMENTATION ON FEATURE BRANCH — NOT ACTIVE ON MAIN, NOT PUBLISHED**

## Owner's operating instruction
Build the workforce inside the existing ULTRON repository and its existing runtime. Do not ask the owner to connect another service, create an account, run a separate platform, buy credits, subscribe, or pay for APIs.

## Single active campaign
- Brand: AIRWISE UK (anonymous public identity).
- Product: Shark NeverChange5 Air Purifier.
- Canonical product destination: https://www.tiktok.com/view/product/1729468961013927739
- Product commission recorded for planning: £4 per sale.
- Displayed price supplied by owner: £89.99, previously displayed as £169.99. Revalidate before any publication.
- All content must include a clear affiliate disclosure where required.
- Do not add Shopify or legacy Scottish Pride / Scottish recovery assets.

## Workforce structure
Every registered specialist agent receives three persistent departments:

### Marketing
- Generate original, platform-specific promotional concepts and content drafts.
- Create title, description, caption, tags, CTA and link placement variants.
- Produce a publishing calendar that respects each platform's rate limits and audience quality.
- Keep a content fingerprint/history to prevent repetitive or duplicate posts.
- Run factual-claim, affiliate-disclosure, brand and asset-rights checks before a draft is marked READY.

### Research
- Gather free public-source evidence on search intent, audience questions, trends, competitors and channel rules.
- Store source URL, retrieval time, evidence excerpt and confidence.
- Distinguish observed facts from hypotheses; do not fabricate search volumes, rankings, reach or conversions.
- Find legitimate indexing and distribution opportunities. No comment spam, link drops, doorway pages or mass duplicate pages.

### Development
- Inspect ULTRON code, workflow health, queue state and test results.
- Build and test improvements in isolated branches.
- Add unit and acceptance tests; record reproducible evidence.
- Never merge, deploy, alter credentials or enable paid services without the applicable approval.

## Registered agents
Apply the three departments to every agent profile in `config/ultron2/operating_system.json`, including PM, NOVA, SALES, FINANCE, OPS, FORGE, GUARDIAN and PIXEL/SEO. Department work must be individually queued, leased, persisted, retried safely and independently evidenced. A department is not an independent LLM unless an actual model runtime exists and passes a zero-cost check.

## Schedule activation gate

The 27-lane department schedule is deliberately disabled unless the repository variable `ULTRON_DEPARTMENT_SCHEDULE_ENABLED` is explicitly set to `true`. Keep it unset while the department handler produces only static plans, AI execution is disabled, or independent verification is not operational. A plan-only result must remain `NOT_VERIFIED` and the worker must leave its issue blocked; it must never be reported as completed or verified. Enable the schedule only after the no-cost execution path produces substantive outputs, independent evidence verification is available, and the first controlled cycle passes review.

## Fifteen-minute operating cycle
1. ULTRON CORE checks campaign status, queue leases, last run, platform restrictions and available free execution budget.
2. Each agent's Marketing, Research and Development queues run independently where dependencies permit.
3. Departments exchange structured outputs and hand off completed work.
4. GUARDIAN checks claims, disclosure, privacy, platform rules and permissions.
5. Results are persisted with timestamps, sources, output hashes, errors and status.
6. Retry transient failures with bounded backoff; do not repeat a completed external action.
7. At cycle end, enqueue the next eligible work and report READY / RUNNING / VERIFIED / BLOCKED / FAILED / NOT VERIFIED.
8. Repeat on the existing 15-minute GitHub Actions schedule only after the workflow is verified to execute real work.

## Publishing and search distribution boundary
The workforce may autonomously research, draft, validate and prepare content. Publishing is allowed only to existing AIRWISE-owned channels with already verified permissions. The latest installation audit found that available Facebook, Instagram, Google Business Profile, Buffer and Metricool destinations were legacy or personal assets rather than verified AIRWISE UK destinations; therefore they must remain blocked. Do not connect anything new.

A search engine cannot be instructed to index an arbitrary affiliate URL everywhere. Search distribution requires useful original content on an owner-controlled, indexable property and compliance with each engine's current submission rules. Do not claim indexing or rankings without evidence.

## Hard zero-cost and safety controls
- £0 spend, no paid API, model, credit, subscription, advertising or new integration.
- If the existing runtime cannot execute a department without a paid provider, mark it BLOCKED; never silently fall back to a paid service.
- No publishing through legacy accounts, personal identities, or unverified destinations.
- No mass duplicate posting, automated unsolicited messages, fake engagement, keyword stuffing or deceptive claims.
- No fabricated price, product claim, review, performance metric, sale or commission.
- Public content remains anonymous under AIRWISE UK.
- Keep approval gates for external actions outside the owner's standing authorisation.

## Acceptance criteria
- Each registered agent has Marketing, Research and Development department records and independent task queues.
- All departments operate using the same canonical campaign and product URL.
- A 15-minute cycle creates real, traceable outputs, not heartbeat-only records or synthetic success.
- Work survives restart; leases recover; retries are idempotent.
- A free-cost guard fails closed before any paid provider is called.
- Tests prove the above, including blocked publishing when channel ownership/permission is unverified.
- The workflow is not called RUNNING until repeated scheduled executions complete real tasks and evidence is independently checked.
- Public publishing remains BLOCKED until existing AIRWISE destination permissions are verified; no new connections are to be requested.
