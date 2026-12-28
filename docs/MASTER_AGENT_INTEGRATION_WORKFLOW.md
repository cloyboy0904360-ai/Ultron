# Master Agent Integration Workflow

**Protocol alignment:** Global Agent Operating Standard v1.1.0  
**Owner:** ULTRON CORE  
**Status:** PROPOSED — review on a feature branch; not production activation  
**Operating timezone:** Europe/London  
**Budget:** £0 upfront; free tiers and already-available credits only

## 1. Purpose and authority

This document defines one coordinated operating workflow for AI agents, LLM providers, MCP servers, automation runtimes and project-specific integrations across the connected GitHub portfolio.

ULTRON CORE is the coordinator and source of truth for cross-project priorities, integration status, dependency mapping, evidence, approvals and reporting. Project repositories retain ownership of their own code, data, credentials, policies and deployment lifecycle. A shared operating standard does not authorise copying code, secrets, customer data or permissions between projects.

The versioned Global Agent Operating Standard remains the higher-level policy. This document adds the integration inventory and operating cadence; it cannot relax that policy.

## 2. Repository portfolio and boundaries

| Repository | Observed purpose / current role | Integration boundary |
|---|---|---|
| `cloyboy0904360-ai/Ultron` | Canonical ULTRON coordination, four-agent policy, task queue and shared engineering source. Production branch is `main-production`. | Cross-project standards, integration contracts and portfolio reporting live here. Production changes only through reviewed PRs and release gates. |
| `cloyboy0904360-ai/Ultron-2` | Private GitHub-native revenue-control scaffold. | Development/sandbox only. Do not treat as production or use paid/private-runner capacity. |
| `cloyboy0904360-ai/ULTRON-` | Separate FastAPI/SQLite operating-system API and seven-role workforce implementation. | Keep its runtime and secrets isolated. Reconcile architecture before proposing any shared code. |
| `cloyboy0904360-ai/CortexPrism-Cloud` | Separate CortexPrism deployment and read-only MCP gateway project. | No ULTRON code, credentials, data or infrastructure are to be copied into it. No live deployment is currently verified. |
| `cloyboy0904360-ai/OneMaster-MCP` | Separate marketplace MCP foundation with approval records and local product drafts. | Marketplace OAuth and live APIs are not connected; approval records do not execute external actions. |
| `cloyboy0904360-ai/Open-ai-LLM` | LLM/ULTRON-labelled repository whose README currently matches the canonical ULTRON README. | Treat as a research/duplicate candidate until its actual code, history and intended ownership are audited. No automatic sync or deletion. |
| `cloyboy0904360-ai/awesome-freellm-apis` | Public free-LLM API directory/reference catalogue. | Discovery only. Provider claims, quotas, terms and model IDs must be checked with official provider sources before use. Never treat a directory listing as billing proof. |
| `cloyboy0904360-ai/omo-dori-mode-experimental` | Experimental coding-agent session/messenger orchestrator. | Optional external tool candidate; do not install, run remote scripts or connect messaging accounts without a separate security and permissions review. |
| `scottishpride369-pixel/Scottish-pride-` | Separate Scottish Pride business command centre and register. | Keep business records separate from ULTRON runtime and AI credentials. No cross-repository secrets or private data. |
| `cloyboy0904360-ai/ASANA_ACCESS_TOKEN` | Private repository name suggests possible credential-related content; contents were not inspected. | Security-review candidate only. Do not fetch, clone, expose or use it as a credential store. Secrets belong in approved secret storage, never source repositories. |

This inventory is a snapshot of repository metadata and the README/docs inspected on 2026-12-28. It is not a complete code or secrets audit.

## 3. Core agent topology

ULTRON CORE coordinates four bounded worker groups:

- **REVENUE:** demand research, opportunities, prospect qualification, sales drafts, SEO and growth.
- **COMMERCE:** product and affiliate checks, sourcing evidence, pricing, listing drafts and fulfilment readiness.
- **OPERATIONS:** engineering, repository maintenance, integration adapters, testing, task routing, automation and recovery.
- **FINANCE_CONTROL:** cost/quota controls, security checks, margin calculations, KPI summaries and settled-revenue evidence.

A worker receives one bounded task with one accountable owner, one repository/project scope, one expected output, explicit acceptance criteria and a stop condition. Capability labels do not create independent autonomous processes.

## 4. Integration lifecycle

Every proposed integration moves through these states in order:

1. **DISCOVERED** — candidate identified with a source and intended use.
2. **REPOSITORY_MAPPED** — owning repository, code entry point and data boundary identified.
3. **TERMS_VERIFIED** — licence, provider terms, free-tier rules, retention and commercial-use conditions checked.
4. **ACCESS_VERIFIED** — account, scopes and read-only access confirmed without exposing credentials.
5. **CONTRACT_DEFINED** — request/response schema, timeouts, rate limits, data classification and failure semantics documented.
6. **SANDBOXED** — mock or local tests pass; no production credentials or external side effects.
7. **COST_GATED** — £0 route and hard limits verified; paid fallback and automatic top-up disabled.
8. **SECURITY_REVIEWED** — least privilege, secret storage, prompt injection, data egress, logging and rollback reviewed independently.
9. **DRAFT_PR** — implementation and tests exist on a feature branch; PR remains draft until acceptance gates pass.
10. **VERIFIED** — tests, independent review and live read-only smoke checks pass with evidence.
11. **APPROVED_FOR_ACTIVATION** — exact scope, account, permissions and action boundary approved where required.
12. **ACTIVE_MONITORED** — activation is confirmed by the external system; usage, failures, quota and health are monitored.
13. **PAUSED / BLOCKED / FAILED / RETIRED** — explicit stop states with reason, evidence and recovery/retirement plan.

A README, API key, successful mock, passing unit test or workflow file is not proof that a live integration works. A model response is not independent factual evidence.

## 5. 24-hour operating cycle

### Continuous/event-driven layer

- GitHub issue events may dispatch one eligible bounded task to the mapped core worker.
- Existing scheduled workers may poll the queue at their configured cadence only when the runtime, runner availability and cost-free execution are verified.
- Each worker must use the canonical protocol, task lease, idempotency key, retry ceiling and evidence record.
- If no verified always-on host exists, the system must describe itself as scheduled/event-driven, not continuously resident or guaranteed 24/7.
- No workflow may wait indefinitely, spawn unbounded agents or retry a paid/failed provider without a hard stop.

### Daily controller cycle — target 08:00 Europe/London

1. **Portfolio scan:** list accessible repositories; inspect canonical instructions, open PRs/issues, recent commits, workflow outcomes and integration status.
2. **Reconcile:** compare the integration registry with actual repository evidence; detect duplicate adapters, stale credentials references, conflicting schedules and scope drift.
3. **Prioritise:** select the single highest-value eligible integration task, while continuing independent approved tasks in other isolated projects.
4. **Research:** verify official documentation, licences, pricing, quotas, data handling, model IDs and eligibility. Record source URL and checked date.
5. **Plan:** create or update a bounded GitHub issue with acceptance tests, dependencies, owner, risk and exact stop conditions.
6. **Build:** work only on a feature branch; add tests before implementation; use mock/local fixtures before live endpoints.
7. **Verify:** run repository-specific lint, tests, security scans, policy validation and read-only smoke tests where access permits.
8. **Review:** independent QA checks security, privacy, cost, correctness and evidence. The implementing agent cannot self-approve a sensitive change.
9. **Report:** update the issue/PR and integration register with status, evidence, exact blockers, costs and next action.
10. **Handoff:** carry incomplete work forward with a durable issue, branch and checkpoint. Do not start a duplicate task on the next cycle.

### Daily report contract

- Repositories checked and any inaccessible repositories.
- Workflows/PRs checked, with exact run IDs and result where available.
- Integrations changed from the previous report.
- Provider/model quotas and cost status, only where directly verified.
- Tasks completed and evidence links.
- Current READY, RUNNING, VERIFIED, BLOCKED, AWAITING APPROVAL, FAILED and NOT VERIFIED items.
- One top priority for the next cycle.
- Exact user action required, if any.

## 6. Provider and model routing

The provider catalogue is discovery input only. Every provider must have a fixed allowlisted endpoint, explicit model ID, secret name, free-tier evidence, hard quota, timeout and stop behaviour.

Current canonical ULTRON documentation identifies Groq `openai/gpt-oss-20b` as the first candidate, with AI disabled until the owner verifies the account's free terms and installs a key securely. NVIDIA NIM, OVHcloud, Chutes and LLM7 are candidates only; their free entitlement and account terms are not yet approved by the canonical code policy.

Rules:

- Prefer local inference only when a suitable persistent host and hardware are already available at £0.
- Use hosted free tiers only after checking the actual account entitlement, model pricing, limits, expiry, data terms and overage behaviour.
- Keep AI disabled when any of these facts is unknown.
- No paid fallback, automatic model rotation, credit purchase, subscription, card-backed trial or top-up.
- Use one provider/model at a time for initial smoke testing; bound prompt/output tokens and requests.
- On 401/403/429, quota exhaustion, uncertain billing, unexpected model ID or provider policy change: stop, record the reason and mark BLOCKED. Do not keep retrying.
- Never send private repository contents, personal data, credentials, financial records or customer data to a hosted model unless that data path is explicitly approved and contractually suitable.
- LLMs may research, classify and draft. They cannot independently authorise tools, spend, publish, sign, transfer funds, change permissions or approve their own output.

## 7. MCP and external tool integration contract

Every MCP/Composio/third-party tool must declare:

- Owning project and repository.
- Exact tool name and schema.
- Read/write classification and data accessed.
- Required account and minimum scopes.
- Authentication method and secret storage location (never the secret value).
- Idempotency and duplicate protection.
- Rate limits, timeout and retry policy.
- Data retention/egress implications.
- Approval requirement and rollback/compensation path.
- Mock tests and live read-only verification evidence.

Start with read-only calls. A write-capable tool remains disabled until its project owner, permitted actions and approval gate are explicit. Tool availability is not authority.

## 8. Security, budget and project isolation

- £0 upfront is mandatory. No paid runner, hosting, inference, API call, subscription, credit purchase, advertising, hardware or upgrade.
- Use public GitHub-hosted runners only for public-safe CI when the repository's current Actions allowance and workflow settings permit it. Private-runner allocation failures remain BLOCKED; do not pay to unblock them.
- Never put secrets in Git, issue bodies, pull requests, logs, model prompts or public reports.
- Never share a secret across repositories by copying its value. Configure separate least-privilege secrets in each owning runtime after owner action.
- Keep production, private development, public research and independent projects separate.
- No direct commits to production/default branches. No automatic PR merge, deployment, publishing, account change, permission change, financial action or legal commitment.
- Do not disable security scans, branch protections, audit trails or approval controls to make a workflow pass.
- External publishing and communications require an existing project-specific authorisation covering the account, audience, content class, cadence and limits.

## 9. Current integration portfolio snapshot

| Work item | Observed state on 2026-12-28 | Next safe gate |
|---|---|---|
| Global agent protocol — ULTRON PR #183 | Draft PR; described as passing six workflow checks on its recorded head. Not merged. | Re-read current head and checks; preserve draft pending independent review. |
| Universal task engine — PR #174 | Draft; execution disabled pending release gates. | Reconcile with the four-agent protocol and task ledger before stacking changes. |
| Durable execution ledger — PR #182 | Draft; library exists but worker, persistent host and approval/auditor services are not connected. | Review current-head checks and adapter/concurrency design. |
| Private Supabase ledger proposal — PR #185 | Draft; isolated local proposal tests reported passing; no hosted schema change. | Keep proposal-only until transactional adapter and production gates exist. |
| Public integration boundary — PR #192 | Draft; scanners reported passing; repository branch protections remain unverified. | Verify GitHub branch protection and push protection manually. |
| Production/integration CI triggers — PR #193 | Draft; awaiting current Actions results per PR description. | Check current checks; no direct production workflow edits. |
| Multi-provider LLM adapter | Documented as feature-branch implementation; Groq first candidate; provider smoke test not live. | Verify current branch, free quota and key storage; run only a one-request approved smoke test. |
| CortexPrism MCP gateway | Read-only design and local tests documented; runner allocation blocked; no hosted service/model account verified. | Preserve isolation; find no-cost test path without private runner spend. |
| OneMaster MCP | Local foundation; marketplace OAuth/API adapters not implemented; no production deployment verified. | Keep approval records distinct from execution; implement mocked read-only adapter tests first. |
| ULTRON- API workforce | Separate seven-role deterministic API scaffold; daily public RSS research workflow documented. | Inspect current Actions evidence and maintain separate runtime/security boundary. |
| Open-source agent/tool candidates | `omo-dori-mode-experimental` inspected as experimental upstream. | Licence/security/host requirements review before any install or adoption. |
| Free LLM directory | `awesome-freellm-apis` lists many providers; its README is a changing catalogue. | Validate each provider against official terms; no blanket approval. |

## 10. Release gates

An integration may be marked VERIFIED only when all applicable items pass:

- Correct repository and project boundary.
- Current official licence, terms, pricing and data handling verified.
- Account entitlement and minimum scopes verified.
- Secret is stored outside source and logs.
- Free hard-stop is tested; no paid fallback or top-up.
- Request/response schema and timeouts tested.
- Failure, retry, duplicate, quota and credential-expiry cases tested.
- Security and prompt-injection boundaries reviewed.
- Independent review completed.
- Current-head CI, security and policy checks pass.
- Live read-only smoke evidence exists where applicable.
- Rollback/pause procedure is documented.
- External side effects remain disabled until exact approval is recorded.

## 11. Immediate execution order

1. Reconcile the current ULTRON PR stack (#183, #174, #182, #185, #192, #193) and avoid duplicate architecture.
2. Confirm the shared protocol and project isolation contract before any agent integration is added.
3. Restore no-cost CI verification paths; do not pay for private runner allocation.
4. Verify the free-provider registry and Groq-first candidate against official account limits; keep AI disabled until the account key is securely installed and free terms are confirmed.
5. Add one-provider smoke-test evidence without enabling production inference.
6. Audit the OneMaster and CortexPrism MCP contracts independently.
7. Connect the task ledger only after persistence, lease fencing, approval service and independent AUDITOR verification are complete.
8. Activate no external write actions until project-specific approvals and live tests pass.

**Operating rule:** one coordinated controller, isolated project adapters, bounded workers, free-only resources, fail-closed permissions and evidence before every completion claim.
