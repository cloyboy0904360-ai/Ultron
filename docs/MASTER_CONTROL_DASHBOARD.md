# ULTRON Master Control Dashboard — 26 December 2026

**Current state:** CONTROLLED INTERNAL RUNTIME VERIFIED · COMMERCIAL PRODUCTION NOT VERIFIED  
**Canonical machine-readable register:** [`config/ultron2/operating_system.json`](../config/ultron2/operating_system.json)
**Active five-stream mission overlay:** [`docs/ACTIVE_FIVE_STREAM_PORTFOLIO.md`](ACTIVE_FIVE_STREAM_PORTFOLIO.md) — current phase scope; legacy six-lane schema remains under controlled migration.  
**Financial ledger:** [`data/finance_ledger.json`](../data/finance_ledger.json)  
**Installation evidence:** [`docs/INSTALLATION_REPORT_2026-12-26.md`](INSTALLATION_REPORT_2026-12-26.md)

## Executive status

| Component | Status | Evidence / boundary |
|---|---|---|
| ULTRON GitHub control plane | VERIFIED / RUNNING | PR #131 merged; six-lane register, eight role contracts, ten business registries and bounded execution installed. |
| ULTRON CI | VERIFIED | [Run 51954603441](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/51954603441) — latest main CI passed after final audit updates. |
| ULTRON security | VERIFIED | [Run 51954603464](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/51954603464) — latest main dependency audit and Gitleaks scan passed. |
| ULTRON runtime | VERIFIED | [Run 51952330649](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/51952330649): four worker jobs succeeded; two synthetic internal tasks completed, two workers idle. |
| Ultron-2 revenue operations | BLOCKED | Latest scheduled workflows failed before job steps; runner ID 0. Its job executor currently simulates completion and is not a verified external execution engine. |
| Make direct connection | VERIFIED READ-ONLY | Scenario 9162767 heartbeat active; 9203342 command active but zero executions. |
| Composio Make | BLOCKED | HTTP 401 invalid token header. |
| Gmail | VERIFIED READ-ONLY | Search and thread retrieval succeeded; no messages sent. |
| YouTube | VERIFIED READ-ONLY | Trucks AI channel `@trucksai-x4t`; 0 uploads, 8 views; publishing permission not tested. |
| HeyGen | VERIFIED ACCOUNT / NOT VERIFIED PUBLISHING | Free workspace; 3 Video Agent allowances remain; no social account connected in HeyGen. |
| Facebook | BLOCKED — WRONG BRAND | OAuth and pages_manage_posts are active, but the only managed Page is legacy Scottish recovery shop. |
| Instagram | BLOCKED — BRAND UNCONFIRMED | Connected professional profile is cloy.brian, not confirmed as AIRWISE UK. |
| TikTok | VERIFIED VIA TIKTOK STUDIO | Existing @briancloy8 account has publishing connected; prior audit found 41 posts, 17 Shark-related, 6,381 views and 25 interactions. Affiliate-link attribution remains NOT VERIFIED. |
| Google Business Profile | BLOCKED — WRONG BRAND | Five legacy Scottish recovery/Scottish Pride locations; no AIRWISE UK location; account unverified/not vetted. |
| Buffer | BLOCKED — LEGACY CHANNELS | Connected channels belong to SupperAI369/Scottish recovery; post read 403, zero API credits. |
| Metricool | BLOCKED — LEGACY BRAND | Only brand is Scottish recovery shop; no AIRWISE UK brand. No scheduled posts found for next seven days. |

## Central command and agent structure

ULTRON is the central controller and approval authority. The existing four deterministic runtime workers remain:

| Worker | Specialist roles mapped | Current evidence |
|---|---|---|
| REVENUE | NOVA, SALES | Synthetic keyword-brief task passed historically; no live customer acquisition or paid conversion verified. |
| COMMERCE | PIXEL / SEO capabilities | Product-quality gate correctly blocks unverified product data; commercial execution not verified. |
| OPERATIONS | PM, OPS, FORGE | Synthetic FORGE code-review checklist completed on issue #137; output is a checklist, not an independent code review. |
| FINANCE_CONTROL | FINANCE, GUARDIAN | Synthetic GUARDIAN security gate completed on issue #138; returned PASS_FOR_REVIEW, not security approval. |

The eight owner-defined roles have instructions, permissions, prohibited actions, input contracts and output contracts. They are capability profiles mapped to four bounded workers, not eight independent always-on LLM agents. Individual role autonomy remains NOT VERIFIED until its own acceptance evidence exists.

## Employment pilot — NOVA (separate from commercial income lanes)

**Current status:** LIVE — bounded GOV.UK discovery and NOVA screening are merged to `main`; first scheduled production run pending.

| Control | Integrated route | Dashboard evidence |
|---|---|---|
| Worker | NOVA capability on the existing REVENUE core worker | Existing `.github/workflows/agent-runtime.yml` issue-label trigger |
| Queue selector | Exactly one `agent:nova` label and one lifecycle label | GitHub Issue labels: `status:ready`, `status:running`, `status:verified`, `status:blocked`, or `status:failed` |
| Handler | `screen_employment_opportunity` | Structured `ULTRON_RESULT` comment with opportunity reference, screening outcome, reasons, risk flags and score factors |
| Privacy | Public opportunity metadata and synthetic test data only | No CV, applicant identity data, credentials or private application records in public Issues/comments |
| Authority | Deterministic screening only | `application_submitted=false`, `employer_contacted=false`, `external_actions_performed=false` |

The issue lifecycle label reports whether ULTRON processed and recorded the task. The separate `screening_status` field reports the deterministic outcome (`QUALIFIED`, `NOT_VERIFIED` or `REJECTED`). A `QUALIFIED` result means the supplied record passed configured rules; it is not independent confirmation that the employer, vacancy or pay terms are genuine.

**Discovery loop (LIVE on `main`; scheduled execution enabled):** `.github/workflows/agent-runtime.yml` runs a bounded NOVA discovery job every six hours (UTC), separate from the four existing scheduled workers. It reads the official GOV.UK Find a job public search pages, filters to explicitly remote records, creates at most five deduplicated NOVA dashboard issues per run, and invokes the existing deterministic worker. It uses no paid API, browser automation, account login or external service credentials. The GOV.UK adapter parses JobPosting structured data and falls back to visible public vacancy text. Only records explicitly marked remote are queued; pay, eligibility and device suitability remain subject to screening.

Missing pay, payout timing, UK eligibility or explicit smartphone compatibility remains `NOT_VERIFIED`; no inferred suitability is promoted to `QUALIFIED`. Roles requiring professional registration or regulated credentials (for example GMC, NMC or HCPC) also remain `NOT_VERIFIED` until credential suitability is confirmed. The source-specific bot marker is required before a GitHub Actions-created issue is trusted by the worker. Public issue comments contain only public opportunity metadata.

MyJobScotland is not yet included: its public disclaimer describes datafeeds under Open Government Licence principles, but an approved feed endpoint has not been established. No application, employer contact, account creation, contract, payment or paid service is permitted. Owner approval remains mandatory for applications, employer contact and all external commitments.


### First activation evidence — 27 December 2026

- Integration PR #159 merged to `main` at `df8886412711a814dd180a9ffd002c314928fe6c` after all observed CI/security checks passed.
- Synthetic end-to-end smoke test: issue [#160](https://github.com/cloyboy0904360-ai/Ultron/issues/160), workflow run `52132407563` succeeded, lifecycle label reached `status:verified`, and structured evidence was recorded.
- First public-source intake: issue [#161](https://github.com/cloyboy0904360-ai/Ultron/issues/161), workflow run `52132570396` succeeded. The PlaytestCloud candidate was processed as `screening_status=NOT_VERIFIED` because device overlay permission and participant suitability remain unconfirmed.
- GOV.UK live-source smoke: workflow run `52134836122` succeeded; two search pages returned 16 detail links, 16 pages parsed, and three explicitly remote candidates were identified. Title-only remote wording was not treated as proof.
- One-record live integration smoke: workflow run `52134967005` succeeded and created bot-authored issue [#163](https://github.com/cloyboy0904360-ai/Ultron/issues/163). The worker processed it, added `status:verified`, and recorded `screening_status=NOT_VERIFIED` with `application_submitted=false`, `employer_contacted=false`, and `external_actions_performed=false`. The example is a remote ENT Consultant role and is not presented as suitable or phone-compatible.
- DevITjobs UK was excluded after its terms were found to prohibit automated access and collection; no DevITjobs feed is used.
- PR [#162](https://github.com/cloyboy0904360-ai/Ultron/pull/162) was merged to `main` as `d0fad7498b9e4f0617df4e5301a7edf2ae642e4b`; the six-hour schedule is now active. At 16:09 UTC, the next scheduled slot was 18:17 UTC. The first scheduled production run is pending.
- No account was created, no onboarding was completed, no employer was contacted, and no application or payment action was taken.

## Six income lanes — operational register

The machine-readable register records project owner, assigned role, current task, task status, last successful execution, generated revenue, received revenue, recorded costs, outstanding approvals, outstanding user actions and next action for every lane.

| Income lane | Owner | Assigned agent | Status / current task | Last successful execution | Generated / received | Costs | Outstanding approvals / next action |
|---|---|---|---|---|---:|---:|---|
| AIRWISE UK — Shark NeverChange5 affiliate | ULTRON programme owner | PIXEL / SEO | NOT VERIFIED — authenticate channels and verify offer/attribution | None recorded | £0 / £0 | £0 | Use TikTok Studio @briancloy8 and verify the Shark affiliate link/attribution; do not use legacy Facebook/Instagram/GBP accounts; identify the correct AIRWISE profiles. |
| SME digital visibility services | ULTRON programme owner | NOVA | NOT STARTED — prepare one demo website visibility and sales-path audit plus a UK SME prospect shortlist | None recorded | £0 / £0 | £0 | Approval required before prospect contact or customer-specific proposal. |
| Business turnaround / revenue-sharing partnerships | ULTRON programme owner | SALES | NOT STARTED — define qualification, mandate checks and revenue-share model | None recorded | £0 / £0 | £0 | Approval required before external approach, mandate or contract. |
| Legitimate digital-asset recovery | ULTRON programme owner | GUARDIAN | BLOCKED — define asset classes, proof of ownership and lawful scope | None recorded | £0 / £0 | £0 | Owner must clarify asset class and approve legal/identity-verification process. |
| Original digital products / content licensing | ULTRON programme owner | PIXEL / SEO | NOT STARTED — select one original product and verify rights/licensing | None recorded | £0 / £0 | £0 | Approval required before licence terms, paid promotion or material distribution commitments. |
| Zero-upfront multi-channel e-commerce | ULTRON programme owner | OPS | BLOCKED — verify one channel/product, fulfilment, returns and unit economics | None recorded | £0 / £0 | £0 | Approval required before account changes, paid services or supplier/fulfilment commitments. |

All six lanes currently show £0.00 verified generated revenue, £0.00 received revenue and £0.00 recorded costs. No lane-specific successful execution is recorded. SME digital visibility is the provisional fastest-payment candidate, not a validated sale.

**Trucks AI is separate from these six income lanes.** It is a YouTube audience-development operation, not an AIRWISE UK sales channel. Read access to `@trucksai-x4t` is verified; publishing permission is not.

**Excluded from active scope:** Shopify, Scottish Pride, Scottish Pride 369 and the legacy Scottish recovery social/Google Business Profile accounts. Do not publish to, edit, reactivate or route AIRWISE work through those assets. The separate North & Mind single-offer draft in Ultron-2 PR #14 is also not part of this six-lane operation.

## Financial position

| Measure | Verified amount |
|---|---:|
| Cleared revenue in ledger | £0.00 |
| Cleared receipts | 0 |
| Recorded spend | £0.00 |
| Available reinvestment | £0.00 |

The financial policy remains: no borrowing, no personal-fund expenditure, no subscriptions or paid credits. Once business revenue is actually cleared and evidenced, 50% may be reinvested and 50% retained. Forecasts, pending commissions, invoices and user-reported sales are not counted as cleared receipts.

## Task queue

71 open non-PR issues remain in the ULTRON repository:

| State | Count |
|---|---:|
| VERIFIED | 33 |
| BLOCKED | 16 |
| FAILED | 8 |
| RUNNING | 1 |
| AWAITING APPROVAL | 1 |
| UNLABELLED | 12 |
| READY | 0 |

The two synthetic acceptance tasks (#137 FORGE and #138 GUARDIAN) completed and moved to VERIFIED. No revenue-generating business task is currently READY. Legacy tasks remain preserved for later reconciliation; they have not been bulk-closed or deleted.

## Approval and execution controls

- £0 upfront; free resources only.
- AI-provider execution remains disabled until a genuinely free provider and cost limits are verified.
- Make heartbeat remains disabled in ULTRON.
- Routine compliant AIRWISE publishing and lawful follow-ups are authorised only within the existing standing authorisation, on verified approved brand accounts and within platform rules.
- New account connections, spending, paid credits, contracts, material commitments, legal attestations, identity verification, sensitive data changes and actions outside approved scope require approval.
- No public content was published, no customer was contacted, no money was spent and no payment was received during this installation audit.

## Next execution priorities

1. Identify and connect the correct AIRWISE UK social accounts; current Facebook, Instagram and GBP connections resolve to legacy/personal profiles and must not be used.
2. Keep Trucks AI separate; verify YouTube upload permission before preparing a publishing workflow.
3. Restore Ultron-2 GitHub Actions runner availability; then run CI on draft PR #15, review the fail-closed patch and merge only if tests pass.
4. Reconcile the 71 open issues and create one bounded, approved business task; the current READY queue is empty.
5. Prepare one SME demonstration audit and evidence-backed prospect shortlist; do not send outreach without the required authority.
6. Verify Make's OpenAI module cost before any execution of scenario 9203342.
7. Review the separate GitHub-first standard PR #144; it remains open and unmerged.

**Production decision:** NOT LIVE for commercial revenue. ULTRON's bounded internal deterministic runtime is operational and verified; customer acquisition, publishing, payment collection and delivery are not yet end-to-end verified.
