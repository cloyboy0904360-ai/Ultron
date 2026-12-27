# ULTRON Employment Department Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a safe, evidence-backed remote-work opportunity pipeline that can identify legitimate UK-eligible, remote and phone-compatible paid work, prepare truthful application material, and measure cleared receipts without disrupting ULTRON's other four income streams.

**Architecture:** Extend the canonical `cloyboy0904360-ai/Ultron` Python control plane and its existing four-worker GitHub Actions runtime. Keep public opportunity metadata and deterministic screening in the public repository; keep all personal application data, private correspondence and payment evidence outside it until a private, authenticated storage and approval path is verified. Start with bounded discovery and qualification; do not enable external submissions or claims of always-on execution.

**Tech Stack:** Python 3.12, existing ULTRON deterministic worker framework, GitHub Issues/Actions, pytest, Ruff, repository validation script. Existing interfaces are reused where observed; new paths below are proposed.

## Global Constraints

- Preserve AIRWISE UK, Trucks AI, AIRWISE Agency and BuilderFlow AI; do not alter their records, workflows or connectors.
- £0 upfront: no purchases, subscriptions, paid credits, borrowing, pre-funding or personal-fund expenditure.
- Use official sources, permitted APIs, connected services or user-provided listings; respect terms and access restrictions. Do not scrape or automate prohibited platform activity.
- Prioritise UK eligibility, remote-only work, phone compatibility, realistic net pay and time to first cleared payment. Do not assume laptop availability.
- Do not fabricate qualifications, work history, availability, identity details or results.
- Public GitHub repository content is limited to synthetic test data and non-sensitive public opportunity metadata. Never store personal applications, private correspondence, client confidential data, identity information or payment records there.
- No bank details, passport details, National Insurance number, passwords or authentication codes may be requested, stored or entered.
- External applications, messages, account creation, acceptance of terms, contracts, legal attestations, identity checks, delivery submissions, spending and payments remain blocked unless the relevant exact-scope authority is available and the destination's terms permit the action.
- Count income as received only when independently evidenced as cleared. Keep expected, pending, disputed and cleared amounts separate.
- GitHub Actions is bounded scheduled/event-driven execution, not a continuously resident 24/7 service. Report actual run evidence and blockers.
- Keep existing six-lane schema and task contracts unchanged unless a separately tested migration is approved. Do not bulk-close or delete legacy issues.

---

### Task 1: Add a source-traceable public opportunity record and validation layer

**Files:**
- Create: `ultron/employment/models.py` (proposed)
- Create: `ultron/employment/validation.py` (proposed)
- Create: `tests/employment/test_models.py` (proposed)
- Create: `tests/employment/test_validation.py` (proposed)
- Modify: `ultron/agents.py` only if a new allowlisted internal operation is required; preserve all existing operation mappings.

**Interfaces:**
- Consumes: JSON-compatible public listing metadata supplied by a permitted source adapter.
- Produces: immutable `OpportunityRecord` and `ScreeningEvidence` structures with stable IDs, source URL, captured timestamp, employer/platform, role description, location/eligibility statements, remote/device requirements, pay basis/currency, payout timing when stated, deadline, source excerpt, risk flags and verification status.
- Proposed public types: `OpportunityRecord`, `ScreeningEvidence`, `ValidationResult`. No personal applicant profile or private application text is accepted by these types.

- [ ] **Step 1: Add focused failing tests**

Test valid public listing metadata; missing or malformed source URL; unsupported currency; negative or non-numeric pay; absent capture timestamp; duplicate stable opportunity IDs; unknown fields containing likely personal-data keys (reject rather than persist); and explicit `NOT_VERIFIED` status when payout or eligibility evidence is absent.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/employment/test_models.py tests/employment/test_validation.py`
Expected: tests fail because the employment package and record validation do not yet exist.

- [ ] **Step 3: Implement the minimum behaviour**

Add typed records and deterministic validation. Preserve supplied source wording; do not infer missing pay, eligibility or payout terms. Validate URL scheme as HTTPS or explicitly allowlisted official source scheme; reject credentials/query secrets in URLs. Store only public listing metadata and short public evidence excerpts. Reject private applicant fields rather than silently dropping them. Duplicate IDs return a clear duplicate result without overwriting an existing record.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/employment/test_models.py tests/employment/test_validation.py`
Expected: all cases pass, including fail-closed handling and duplicate preservation.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/test_agents.py tests/employment`
Expected: existing agent tests remain unchanged and the new employment tests pass.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/employment/models.py ultron/employment/validation.py tests/employment/test_models.py tests/employment/test_validation.py
git commit -m "feat: add validated employment opportunity records"
```

### Task 2: Implement deterministic opportunity screening and prioritisation

**Files:**
- Create: `ultron/employment/screening.py` (proposed)
- Create: `tests/employment/test_screening.py` (proposed)
- Modify: `docs/ACTIVE_FIVE_STREAM_PORTFOLIO.md` only to add an evidence-backed employment status reference after tests pass; do not rewrite other streams.

**Interfaces:**
- Consumes: validated `OpportunityRecord` plus explicit screening policy.
- Produces: `ScreeningResult` containing `QUALIFIED`, `REJECTED`, `BLOCKED` or `NOT_VERIFIED`, reasons, risk flags, and a deterministic priority score with factor breakdown.
- Screening policy inputs: UK eligibility, remote requirement, phone compatibility, fee-free requirement, pay/payout evidence, platform legitimacy evidence, AI-use restrictions, deadline and task-fit evidence.

- [ ] **Step 1: Add focused failing tests**

Cover: upfront fee or equipment purchase required (reject); money-forwarding or deposit request (reject); in-person-only or non-UK-ineligible listing (reject); remote and phone compatibility unknown (not verified); employer or payout unverifiable (not verified); confirmed UK remote phone-compatible role with no fees (qualified); AI use prohibited (flag/reject according to the source's explicit terms); and deterministic ranking that prioritises credible near-term cleared payment over headline pay.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/employment/test_screening.py`
Expected: tests fail because the screening policy and result type do not yet exist.

- [ ] **Step 3: Implement the minimum behaviour**

Implement explicit, inspectable rules. Never convert missing evidence into a pass. Reject fees, deposits, kit purchases, pre-funding, money-forwarding and pressure-to-pay schemes. Keep unverifiable employer/payout information at `NOT_VERIFIED`, not qualified. Score only qualified records; expose each score factor and do not present the score as a probability of being hired.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/employment/test_screening.py`
Expected: all screening and ranking cases pass with exact reason codes.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/employment tests/test_agents.py`
Expected: screening tests pass and existing worker operation allowlists are unchanged.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/employment/screening.py tests/employment/test_screening.py docs/ACTIVE_FIVE_STREAM_PORTFOLIO.md
git commit -m "feat: screen and prioritise remote work opportunities"
```

### Task 3: Establish private application-data and owner-approval boundary

**Files:**
- Create: `ultron/employment/private_store.py` (proposed interface; backend implementation depends on the decision below)
- Create: `ultron/employment/application.py` (proposed)
- Create: `tests/employment/test_private_store.py` (proposed)
- Create: `tests/employment/test_application.py` (proposed)
- Modify: `ultron/authority.py` only to add narrowly scoped employment action names after the private approval mechanism is selected and threat-modelled.
- Do not place real data or application drafts in public GitHub Issues, comments, workflow logs or artifacts.

**Interfaces:**
- Consumes: qualified opportunity, owner-confirmed profile facts, exact application draft and selected destination.
- Produces: private `ApplicationRecord`, immutable draft version, approval request bound to exact destination and content hash, and an auditable submission result only if a secure owner approval is verified.
- Proposed methods: `PrivateEmploymentStore.save_application(record)`, `get_application(application_id)`, `save_draft_version(application_id, content)`, and `record_submission(application_id, approval_id, provider_reference)`. Storage implementation must not write to the public repository.

- [ ] **Step 1: Add focused failing tests**

Test that public-repository storage is refused; private data is never emitted to logs or exceptions; unsupported personal claims are rejected; missing owner-confirmed facts remain placeholders; changed draft content invalidates prior approval; changed destination invalidates prior approval; expired or replayed approval is rejected; and an unapproved submission request produces no network call or external side effect.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/employment/test_private_store.py tests/employment/test_application.py`
Expected: tests fail because the private storage and application boundary do not yet exist.

- [ ] **Step 3: Implement the minimum behaviour**

Implement a storage interface with fail-closed behaviour and a fake in-memory backend for tests only. Add truthful application-draft generation from an explicit owner-confirmed fact set; do not invent qualifications, work history, availability or personal details. Require a separate private backend and authenticated owner approval provider before enabling persistence of real personal data or submission. Do not reuse public GitHub issue-comment approvals for real applicant data.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/employment/test_private_store.py tests/employment/test_application.py`
Expected: all privacy, content-hash, destination-binding and no-side-effect tests pass; real storage and submission remain disabled without configured verified adapters.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/employment tests/test_authority.py tests/test_approval_store.py`
Expected: existing authority and synthetic approval behaviour remains unchanged; no public issue receives personal data.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/employment/private_store.py ultron/employment/application.py tests/employment/test_private_store.py tests/employment/test_application.py ultron/authority.py
git commit -m "feat: add private employment application boundary"
```

### Task 4: Integrate employment discovery with the bounded REVENUE worker and evidence dashboard

**Files:**
- Modify: `ultron/agents.py` (observed existing REVENUE operation allowlist)
- Modify: `ultron/worker.py` (observed one-shot issue worker)
- Modify: `.github/workflows/agent-runtime.yml` (observed event/scheduled worker workflow)
- Modify: `docs/GITHUB_ACTIONS_RUNTIME.md` (observed runtime contract)
- Modify: `docs/ACTIVE_FIVE_STREAM_PORTFOLIO.md` (observed portfolio overlay)
- Create: `tests/employment/test_worker_integration.py` (proposed)

**Interfaces:**
- Consumes: validated public opportunity records and screening results from Tasks 1–2.
- Produces: bounded REVENUE worker result with source references, qualified/rejected/blocked counts, next internal task, run correlation ID and status. Public queue payloads contain only non-sensitive public metadata.
- Reuses: `AGENT_OPERATIONS`, `execute_task`, `AgentWorker.run_once`, and the existing `ultron-task` issue contract. Do not change the six-lane schema or legacy issue lifecycle.

- [ ] **Step 1: Add focused failing tests**

Test that only REVENUE-owned allowlisted employment operations run; malformed or untrusted issues are blocked; an issue with missing source evidence cannot become qualified; duplicate issue events do not create duplicate opportunity records; one invocation processes only its bounded task; worker failure records a failure reason; and completion evidence includes source references and a run correlation ID without private applicant fields.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/employment/test_worker_integration.py`
Expected: tests fail because employment screening is not connected to the worker contract.

- [ ] **Step 3: Implement the minimum behaviour**

Add one narrowly scoped internal operation (recommended name: `screen_employment_opportunity`) to the REVENUE allowlist. It accepts only a validated public opportunity record and returns deterministic screening evidence. Preserve existing operations and worker lifecycle. Keep the workflow's existing permission scope unless a separately reviewed requirement proves a change necessary. Do not add application submission, email, browser automation, account creation or payment actions. Keep AI provider execution disabled unless zero-cost eligibility is independently verified.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/employment/test_worker_integration.py`
Expected: the new operation works for valid public metadata and fails closed for malformed, duplicate, untrusted or sensitive payloads.

- [ ] **Step 5: Run the affected integration check**

Run: `ruff check .`
Run: `pytest -q`
Run: `python scripts/validate_repository.py`
Expected: Ruff reports no violations, all existing and new tests pass, and repository validation succeeds. Run the existing four-worker synthetic smoke test and record actual workflow run IDs/timestamps before marking runtime integration VERIFIED.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/agents.py ultron/worker.py .github/workflows/agent-runtime.yml docs/GITHUB_ACTIONS_RUNTIME.md docs/ACTIVE_FIVE_STREAM_PORTFOLIO.md tests/employment/test_worker_integration.py
git commit -m "feat: integrate employment screening with revenue worker"
```

---

## Unresolved externally observable decisions

1. **Private storage and approval backend:** choose between a dedicated private GitHub repository with its own authenticated workflow, an existing connected private workspace with verified access controls, or another zero-cost private store. This decision changes credentials, data boundaries, workflow topology and tests. Until selected and independently verified, real application drafts and personal data remain outside ULTRON's public repository and live submissions remain disabled.
2. **Permitted opportunity sources:** approve the initial list of official job platforms and public employer career sites only after their terms, UK eligibility coverage and access method are checked. No source is assumed to permit automated collection or application submission.
3. **Application submission policy:** decide whether the delegated authority covers routine applications after a secure private approval mechanism is in place, or whether each application must remain a separately confirmed action. Legal attestations, identity checks, contracts, financial commitments and sensitive disclosures remain excluded from blanket delegation.
4. **Notification destination:** use Slack only after the intended workspace and private channel are verified; otherwise report through the existing GitHub dashboard without exposing personal data.

**Release gate:** The first usable release is public-source discovery and deterministic qualification only. It is not LIVE for personal applications until Task 3's private backend and authenticated approval controls are independently verified. It is not LIVE for external submissions until the submission adapter, platform terms and exact authority checks pass. No income is reported as received until settlement evidence confirms cleared funds.
