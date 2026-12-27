# ULTRON — Active Five-Stream Portfolio Control

**Snapshot:** 27 December 2026, 23:27 UTC  
**Canonical controller:** `cloyboy0904360-ai/Ultron`  
**Portfolio scope:** Five user-approved operating workstreams. This document is the current mission overlay; it does not silently rewrite the legacy six-lane schema in `config/ultron2/operating_system.json`.

## 1. Executive control status

**Stage 1: PARTIALLY COMPLETE — CORE CONTROL PLANE AND ADDITIONAL ENGINEERING BRANCHES VERIFIED; PRODUCTION CONNECTORS, DURABLE HOSTING AND REVENUE OPERATIONS REMAIN BLOCKED.**

The GitHub-first command structure, four bounded worker roles, issue-based task queue, status vocabulary, completion gates, financial controls and audit trail already exist. The five current workstreams are mapped below.

The four core workers are deterministic Python handlers executed through GitHub Actions. They are not independent LLM agents, and the runtime is not an always-on 24/7 controller. AI-provider execution is disabled by default. Do not describe role profiles as independently autonomous until each passes its own acceptance tests.

## Latest engineering evidence — 27 December 2026

The following are verified repository facts, not production revenue or live-service claims:

- **PR #144:** the universal GitHub-first operating standard is merged.
- **PR #174:** the universal five-stream core engine has current-head CI, Python, security, approval-control and provider-free CLI checks passing. It remains draft; durable shared state, recovery, browser bridge, monitoring and release gates are not all complete.
- **PR #171:** the AIRWISE workforce branch has current-head lint, full tests, controls dry-run, policy, security, approval and provider-free CLI checks passing. It includes 27 profile/department lanes and a shared concurrency lock between issue-triggered and scheduled department work. The 15-minute schedule is still explicitly disabled. Department work remains plan-only and NOT VERIFIED; no publishing is enabled.
- **PR #182:** the durable five-stream SQLite ledger and pipeline definitions have current-head CI, Python, security, approval and provider-free CLI checks passing. It includes bounded retries, stale-lease fencing, signed AUDITOR receipts and private database permissions. It remains draft and is not connected to the live GitHub worker or a persistent private host.
- **PR #181:** its earlier core-worker concurrency approach is superseded by the more precise profile/department lock in PR #171.
- **Private-repository CI:** Ultron-2, CortexPrism-Cloud and OneMaster-MCP Actions runs failed before any job steps (`runner_id: 0`, zero steps). Exact probe runs: Ultron-2 `52188418901`, CortexPrism-Cloud `52188556998`, OneMaster-MCP `52188561917`. The owner supplied the Ultron-2 Actions annotations on 27 December: GitHub did not start either the unit-test job or hosted-runner probe because recent account payments had failed or the spending limit needed to be increased. This confirms an account billing/spending-limit restriction for Ultron-2 runner allocation; it does not prove the same billing cause for the other two repositories until their annotations are inspected. No test steps ran, so these hosted CI results are NOT VERIFIED, not code-test failures. Do not increase spending, purchase credits, upgrade, or enable paid runners. Continue only with already-available free/provider-free local checks; retain hosted CI as BLOCKED. CortexPrism-Cloud's local Node 22 suite passed 34/34 tests, but its Cortex process still uses `deno run --allow-all` and has egress; deployment remains blocked.

These pull requests remain drafts pending independent review and their individual activation gates. A green CI result verifies code checks only; it does not prove continuous operation, publishing permissions, live model execution or cleared revenue.

## 2. The five active income workstreams

| # | Workstream | Primary role | Supporting roles | Current status | Stage 1 operating assignment |
|---|---|---|---|---|---|
| 1 | AIRWISE UK — Shark NeverChange5 affiliate | PIXEL / SEO | NOVA, OPS, FINANCE, GUARDIAN | NOT VERIFIED | Maintain the approved Shark offer, verify product/commission/attribution, prepare compliant content, track clicks and cleared commissions. Use only brand-confirmed channels. |
| 2 | Trucks AI — AI and the future of UK trucking | PIXEL / SEO | NOVA, OPS, FINANCE, GUARDIAN | NOT VERIFIED | Build original, fact-checked documentary explainers and Shorts; verify the correct channel, upload permission, rights and monetisation eligibility before publishing or claiming revenue. |
| 3 | AIRWISE Agency — SME digital visibility and AI services | NOVA | SALES, FORGE, OPS, FINANCE, GUARDIAN | NOT STARTED | Prepare one demonstrable website visibility/sales-path audit, a defined service scope and evidence-backed UK SME prospect research. No prospect contact without the required approval. |
| 4 | BuilderFlow AI — construction-business workflows | NOVA | FORGE, SALES, OPS, FINANCE, GUARDIAN | NOT STARTED | Prepare one working construction workflow demonstration, document the problem solved, delivery boundaries and commercial terms. No client contact, contract or deployment without approval. |
| 5 | Remote online employment | NOVA | SALES, FINANCE, GUARDIAN | PARTIALLY VERIFIED | The bounded discovery integration and a GitHub smoke test have been reported as successful; automatic vacancy discovery, eligibility review and the full application workflow remain incomplete. Prepare tailored material only; no fabricated experience or submission/attestation without the required personal approval. |

### Revenue recognition

The central finance ledger currently records **£0 cleared receipts and £0 recorded spend**. A previously user-reported affiliate sale/commission is not counted as cleared revenue until supported by a provider statement and settlement reference. Forecasts, clicks, views, pending commissions, proposals and job applications are not received income.

## 3. Role and authority map

ULTRON CORE is the central coordinator and approval gate. The four worker roles are:

- **REVENUE:** NOVA and SALES capabilities — opportunity research, qualification, factual offer preparation and draft communications.
- **COMMERCE:** PIXEL / SEO and product capabilities — content preparation, product/affiliate checks, claims and channel metadata.
- **OPERATIONS:** PM, OPS and FORGE capabilities — sequencing, technical work, workflow readiness, evidence capture and recovery preparation.
- **FINANCE_CONTROL:** FINANCE and GUARDIAN capabilities — calculations, ledger reconciliation, policy checks, risk flags and approval escalation.

These are capability mappings, not eight separate autonomous agents. Existing worker execution is bounded and allowlisted. Workers cannot independently publish, send customer messages, sign contracts, spend, transfer, refund, deploy or change connected accounts.

## 4. Canonical command structure

1. GitHub repository `cloyboy0904360-ai/Ultron` is the canonical source of instructions, work orders, task status and evidence.
2. GitHub Issues are the task queue. Every executable task requires an authorised author, exactly one mapped agent label, `status:ready`, a valid `ultron-task` contract and an allowlisted operation.
3. Lifecycle: `READY → RUNNING → VERIFIED`; missing evidence or permissions must remain `BLOCKED`, `AWAITING_APPROVAL` or `NOT_VERIFIED`.
4. Completion gates: `CORRECT → COMPLETE → CONNECTED → WORKING → LIVE → MEASURED → EVIDENCE CAPTURED`.
5. Slack is for internal alerts and coordination only. GitHub remains the system of record.
6. Every stream reports its owner, assigned role, current task, status, dependencies, evidence, approvals, revenue generated, revenue received, costs and next action.

## 5. Live connector and repository audit

Last observed read-only on 26 December 2026; connector state was not rechecked on 27 December:

| System | Observed state | Operational decision |
|---|---|---|
| GitHub — canonical `Ultron` | Connected account has repository access. Main CI and Security workflows passed at 16:53 UTC; latest Revenue Opportunity Lab, Market Intelligence and GTM report runs also succeeded. | **VERIFIED** for repository control and CI only; not commercial production. |
| Slack | Active connection. Workspace is named `Recoveyshop`; `#command-centre` and `#approvals` exist. The command-centre contains the AIRWISE preparation/approval-gate handover. | **CONNECTED / INTERNAL USE**. Keep customer communications out of agent authority. |
| Composio | The Composio management connection and Slack/Make toolkit connections report ACTIVE. Multiple Make account aliases exist. | **CONNECTED, NOT END-TO-END VERIFIED**. Use only the intended account and verified tool scopes. |
| Make — ULTRON heartbeat `9162767` | Scenario is active. Recent recorded runs are successful, but the latest returned run history is 23 December; each observed run used 3 credits. Its modules have no third-party app connection entries. | **ACTIVE BUT NOT VERIFIED AS THE REQUIRED COMMAND BUS**. This conflicts with the GitHub runtime documentation, which says heartbeat delivery is disabled. Do not deactivate or modify without the required approval. |
| Make — single-mission command `9203342` | Scenario is active and was edited 25 December. It has a webhook, datastore and OpenAI module, but no recorded executions and no connected app entries. | **NOT VERIFIED**. Do not call it operational or run it until its configuration, cost/credit behaviour and output are checked. |
| Buffer | Connected organization is `My organization`; API credit balance is zero. Six channels are visible, including TikTok `briancloy8` (locked), Instagram `cloy.brian`, legacy Scottish recovery Facebook and Google Business profiles, LinkedIn and X. | **BLOCKED FOR AIRWISE**. Channels are not confirmed AIRWISE UK brand assets; do not publish or spend credits. |
| Metricool | One brand is present: `Scottish recovery shop`, with legacy/personal social profiles. | **BLOCKED FOR AIRWISE**. Do not route AIRWISE posts through this brand. |
| YouTube | The existing audit records read access to the Trucks AI channel, but upload permission is not verified. | **READ-ONLY / NOT VERIFIED FOR PUBLISHING**. |
| `Ultron-2` repository | Numerous Actions workflows failed on 26 December before useful execution; PR #15 proposes a fail-closed repair but its CI is blocked by runner allocation. | **BLOCKED**. Do not use as an execution controller until runner and test evidence pass. |
| `ULTRON-` repository | Its free-revenue research workflow has recent successful runs. PR #4 remains open; its own description says production handlers and deployment are unverified. | **AUXILIARY / NOT PRODUCTION**. Do not treat it as the canonical controller. |

### Important connector discrepancy

The Make heartbeat scenario is active even though the canonical GitHub runtime documentation says heartbeat delivery is disabled. The single-mission command scenario is also active but has no run evidence. This discrepancy is recorded for controlled reconciliation; no scenario was changed during this audit.

## 6. Legacy scope and exclusions

The canonical JSON registry and dashboard still contain six earlier opportunity lanes: Shark affiliate, SME digital services, business turnaround partnerships, digital-asset recovery, digital products/licensing and multi-channel e-commerce. The current five-stream mission above supersedes those lanes as the active portfolio for this operating phase.

Do not reactivate Scottish Pride, Scottish recovery, Shopify, Tiny Harbour, old eBay/Etsy missions, or unrelated legacy campaigns. Keep digital-asset recovery, generic e-commerce and other superseded opportunities outside the active queue unless the owner explicitly reopens them.

The six-lane JSON schema is currently enforced by `scripts/validate_ultron2_registry.py` and its tests. A future registry migration must update the schema validator, tests, dashboard and all dependent documentation together; do not simply delete lanes or weaken validation.

## 7. Financial and approval controls

- Zero upfront spend. No borrowing, personal-fund expenditure, paid subscriptions or paid credits.
- No external customer contact, job application submission, contract, legal attestation, identity verification, account change, publishing on an unverified brand account, production deployment or irreversible change without the applicable approval.
- Routine publishing authority applies only to the correct, verified, approved AIRWISE UK accounts and compliant content. Current Buffer/Metricool brand mismatches mean those routes remain blocked.
- Revenue is recognised only after a cleared receipt with a provider reference.
- Reinvestment rule: 50% of cleared business revenue may be reinvested within the approved limits; 50% retained. With £0 verified cleared revenue in the ledger, available reinvestment is £0.

## 8. Stage 1 acceptance checklist

- [x] Canonical GitHub repository identified.
- [x] Repository operating instructions and safety rules inspected.
- [x] Existing worker roles, issue queue and completion gates inspected.
- [x] Five current income workstreams mapped to role owners.
- [x] Slack command-centre and approvals channels located and read.
- [x] Composio, Make, Buffer and Metricool connection state inspected.
- [x] Legacy repositories and workflow blockers recorded.
- [ ] Merge this five-stream portfolio overlay through the repository's required review process.
- [ ] Reconcile the legacy six-lane machine-readable register with this five-stream mission without weakening validation.
- [ ] Resolve the Make heartbeat/command-scenario discrepancy through a separately authorised change.
- [ ] Verify correct AIRWISE social accounts and Trucks AI YouTube upload permissions before any publishing workflow is enabled.

**Stage 1 exit decision: NOT YET VERIFIED.** The command structure and audit are established, but the portfolio overlay awaits repository review, the machine-readable registry still has the legacy six-lane schema, and connector/brand mismatches remain. No public post, customer message, job application, payment, purchase, account change, scenario change or deployment was made during this stage-one audit.
