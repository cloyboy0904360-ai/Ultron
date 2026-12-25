# AIRWISE UK — ULTRON Master Control Dashboard

## Mission

One integrated, zero-upfront-cost income operation. ULTRON CORE coordinates four core agents and one shared task/evidence system. The Shark NeverChange5 affiliate campaign remains one revenue lane; market research, customer acquisition, paid research and digital services are part of the same operation.

## Core agents

| Agent | Responsibilities | Runtime status |
| --- | --- | --- |
| REVENUE | Market research, opportunity discovery, customer qualification, acquisition strategy, sales and outreach drafts | NOT VERIFIED — deterministic handlers exist; end-to-end four-agent smoke test remains required |
| COMMERCE | Product and affiliate checks, price/commission evidence, commercial readiness and fulfilment checks | NOT VERIFIED — deterministic handlers exist; end-to-end four-agent smoke test remains required |
| OPERATIONS | GitHub Skills, code, task orchestration, automation, integration health, tests and failure recovery | NOT VERIFIED — deterministic handlers exist; end-to-end four-agent smoke test remains required |
| FINANCE_CONTROL | Costs, fees, margins, settlement reconciliation, KPIs and security controls | NOT VERIFIED — deterministic handlers exist; end-to-end four-agent smoke test remains required |

ULTRON CORE is the orchestrator and approval authority, not an additional worker. Existing handlers are deterministic Python operations; they are not proof of independent always-on LLM agents.

## Integrated revenue lanes

| Lane | Scope | Current evidence |
| --- | --- | --- |
| Shark NeverChange5 affiliate | TikTok Shop affiliate offer; approved content across TikTok, YouTube, Instagram, Facebook and Google Business Profile where each platform's rules permit | User-provided product link and commission terms; live sale and payout must be verified in TikTok Shop |
| Paid research / AI evaluation | UK-eligible, no-fee research and evaluation tasks | Research and eligibility must be checked on each provider's official terms; applications are not earnings |
| SME digital services | Bounded workflow automation, missed-enquiry/quote recovery and admin workflow services | Commercial hypotheses only; buyer demand and pricing remain unvalidated |
| Other zero-upfront opportunities | Legitimate referral, licensing, contributor, testing and research routes | Candidate only until eligibility, costs and payout conditions are verified |

No Shopify work is in scope. No unrelated legacy product missions are active.

## Existing technical assets

| Component | Purpose | Status |
| --- | --- | --- |
| Market Intelligence | Public-source technology signal collection and Markdown artifact | IMPLEMENTED; schedule/run evidence must be checked independently |
| Revenue Opportunity Lab | Ranks and documents zero-upfront revenue hypotheses | IMPLEMENTED; not a lead database or proof of demand |
| Four-agent queue | GitHub Issues, bounded task execution, leases and evidence comments | IMPLEMENTED; runtime and recovery smoke tests remain |
| GTM lifecycle model | Source-traceable research records, sequential stages, approval and settled-payment gates | IN DEVELOPMENT in PR #129 |\n| Finance and publishing controls | 50/50 cleared-receipt allocation, spending cap, persistent JSON audit ledger and approved-channel publishing authorisation | IN DEVELOPMENT in PR #129; CI verification pending |
| Composio client | Integration adapter foundation | CONFIGURATION / CONNECTION NOT VERIFIED |
| Free model provider | OpenRouter free-model adapter and explicit opt-in controls | PR #128 OPEN; AI remains disabled by default |
| Shared LLM adapter | Provider-neutral OpenRouter and Free-LLM Router adapter with no-card provider allowlist | PR #143 DRAFT; CI passed on clean PR head; Security scan pending; live router NOT VERIFIED |
| External delivery | Customer contact, publishing, account changes and deployment | DISABLED pending separate approval and end-to-end verification |

## Engineering status

| Item | Status | Evidence / next action |
| --- | --- | --- |
| Repository foundation and CI | VERIFIED historically on main | Existing CI/security checks have passed on prior commits; every new change must pass again |
| Unified GTM pipeline | RUNNING | PR #129; source-traceable lifecycle model and evidence gates under review |
| PR #129 checks | VERIFIED ON CURRENT HEAD | CI, lint, full tests, repository policy validation and security workflow succeeded for commit `daa98559d42d4327e031672ff1ca8d61a4b42316` |
| PR #143 checks | VERIFIED ON IMPLEMENTATION HEAD | CI, lint, tests, controls dry-run and repository policy validation passed on clean PR commit `c666c7a`; Security scan is running on that commit; live router smoke test remains NOT VERIFIED |
| PR #128 / PR #141 reconciliation | INTEGRATED IN PR #143 | Consolidated draft includes OpenRouter zero-price checks, Free-LLM Router adapter and shared architecture; not merged |
| PR #128 free model and runtime gate | OPEN | Review and verify separately; do not enable AI or external delivery implicitly |
| Four-agent runtime | NOT VERIFIED | Run one bounded smoke task through each core agent, inspect evidence and test stale-lease recovery |
| Market/revenue schedules | IMPLEMENTED, LIVE EXECUTION NOT VERIFIED | Inspect latest scheduled runs and artifacts |
| Composio connections | NOT VERIFIED | Read-only connection and action discovery required before integration claims |
| Revenue | NOT VERIFIED | No new sale or settled payment is claimed by this dashboard |

## Operating sequence

1. Complete and verify the GTM lifecycle model and evidence gates.
2. Add tested persistence/reporting and connect approved GTM tasks to the existing REVENUE worker.
3. Verify scheduled market and revenue research artifacts.
4. Run dry-run smoke tests through all four agents; verify queue lease and recovery behaviour.
5. Verify Composio and any other required integrations read-only, without changing accounts.
6. Prioritise one opportunity at a time using the rule: **ONE REVENUE OPPORTUNITY → COMPLETE → LAUNCH → GET PAID → STABILIZE → AUTOMATE → NEXT.**
7. Keep each external action behind its own explicit approval.

## Global controls

- No upfront or personal funding. Each evidenced cleared business receipt is split 50% reinvestment / 50% retained; routine spend cannot exceed the cleared reinvestment balance. Pending/projected receipts, personal funds, borrowing, overdrafts and recurring commitments are blocked.
- Research, analysis, code preparation and drafts may proceed autonomously when source evidence supports them. Routine compliant content publication is authorised on TikTok, YouTube, Instagram, Facebook and Google Business Profile under AIRWISE UK, subject to platform rules, affiliate disclosures and audit logging.
- No customer messages, accepting terms, registering accounts, recurring commitments, borrowing, personal-fund spending, account changes, merge or production deployment without separate approval. Publishing is pre-authorised only within the approved channel/content safeguards; spending is pre-authorised only within the cleared 50% reinvestment pool.
- Do not invent customers, leads, sales, payouts, conversion rates or successful runs.
- Keep personal data minimal. Never place credentials, payment details or sensitive personal information in agent prompts, GitHub issues or logs.
- A lead is not a customer; an invoice or payment link is not revenue; revenue is counted only after settlement is independently evidenced.

## Production decision

**NOT LIVE — controlled development and verification only.** GitHub code and scheduled workflows do not by themselves prove a continuously operating AI agency. AI-provider use, customer contact, publishing, connected-account writes and production deployment remain disabled until the relevant technical checks pass and each action is separately approved.
