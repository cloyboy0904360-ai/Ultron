# Revenue Opportunity Engine — implementation specification

**Status:** Design baseline; implementation not yet authorised for merge or deployment.  
**Repository:** `cloyboy0904360-ai/Ultron`  
**Isolation branch:** `feature/revenue-opportunity-engine-spec`  
**Control plane:** ULTRON CORE  
**Scope:** Research intake, evidence verification, ranking, agent allocation, business-build lifecycle and later financial reporting.

## 1. Architecture decision record

### ADR-001: Registry storage

**Decision for the first release: use GitHub Issues as the durable opportunity registry, behind a repository-owned storage interface.**

Reasons:

- The current ULTRON runtime is GitHub Issues plus bounded GitHub Actions jobs; it is not an always-on service.
- GitHub Issues already provide durable records, labels, comments, author identity and an API that the current runtime can access.
- A local JSON file or SQLite database in a GitHub Actions runner is not durable across independent runs unless a persistent volume or external database is introduced.
- Introducing a hosted database now would add credentials, operational complexity and potentially recurring cost, contrary to the £0-upfront constraint.
- The storage interface keeps the implementation portable so a database backend can be added later without changing the opportunity domain model.

**Known limitations:** GitHub Issues are not a high-throughput transactional database. API rate limits, search indexing delay, concurrent issue creation and comment pagination must be handled. The first release must include rate-limit-aware retries, deterministic idempotency keys, bounded batches and duplicate reconciliation. If measured volume or API limits make the registry unreliable, ULTRON must pause intake and propose a separately approved database migration. It must not silently create a paid dependency.

### ADR-002: Hybrid agent execution

**Decision: deterministic controls remain authoritative; AI is an optional advisory adapter.**

The current `ultron/ai_adapter.py` and `ultron/model_policy.py` provide an opt-in, read-only OpenRouter analysis path with an explicit free-model allowlist. Reuse this boundary rather than introducing another provider or agent runtime.

AI may assist with:
- Extracting candidate opportunities from permitted research material.
- Classifying opportunity type and customer segment.
- Summarising source evidence and identifying contradictions.
- Suggesting verification questions and next research steps.
- Drafting a rationale for human/ULTRON review.

Deterministic code remains authoritative for:
- Input and source validation.
- Evidence provenance and timestamps.
- Deduplication and record identity.
- Verification state and hard risk gates.
- Scoring, ranking and eligibility.
- Agent permissions, task allocation and lifecycle transitions.
- Approval gates and financial calculations.

AI output is untrusted input. Validate its schema and bounds, retain the original source references, label model-generated claims as unverified, and never let model text change permissions or directly trigger external actions. If AI is disabled, unavailable, rate-limited or returns invalid output, deterministic research intake and workflows must continue or fail closed as appropriate.

The existing free-model policy must remain fail-closed: do not select a model unless the configured allowlist explicitly identifies a free variant and the provider catalogue reports zero prompt and completion pricing. No paid fallback.

## 2. System context and existing modules

Extend the canonical `Ultron` repository. Do not create a parallel controller or revive the legacy `Ultron-2` job executor as an execution authority.

| Existing module | Reuse |
|---|---|
| `ultron/revenue_opportunities.py` | Existing opportunity concepts and deterministic scoring baseline; replace static-only input gradually |
| `ultron/market_intelligence.py` | Research-source discovery and source capture |
| `ultron/gtm_pipeline.py` | Existing lifecycle and atomic local JSON persistence patterns; do not conflate prospect records with opportunity records |
| `ultron/github_queue.py` | GitHub Issues access and bounded queue semantics; extend only through tested interfaces |
| `ultron/agents.py` | Four core-agent allowlists |
| `ultron/ai_adapter.py` | Opt-in AI analysis, profile restrictions, prompt screening and structured response validation |
| `ultron/model_policy.py` | Explicit free-model selection |
| `ultron/finance_controls.py` | Existing financial safeguards; preserve and reuse |
| `config/ultron2/operating_system.json` | Operating policy and agent registry; update only after interfaces and tests are agreed |

No existing production release gate is weakened by this project.

## 3. Domain model

### 3.1 Opportunity record

One GitHub Issue represents one opportunity. The issue number is the canonical registry identifier; the body contains a versioned `ultron-opportunity` JSON block.

Required fields:

- `schema_version`: integer, initially 1.
- `opportunity_id`: stable identifier, generated from a canonical deduplication key.
- `title`: concise commercial description.
- `customer_segment`: intended buyer/user segment.
- `problem`: customer problem being addressed.
- `offer_hypothesis`: proposed product/service/solution.
- `revenue_model`: how payment could be earned.
- `geography`: target market or jurisdiction.
- `sources`: source references; never empty for a research candidate.
- `evidence_status`: one of `DISCOVERED`, `EVIDENCE_PENDING`, `VERIFIED`, `REJECTED`, `CONFLICTED`.
- `verification_confidence`: bounded 0–100, explicitly an assessment rather than a statistical probability.
- `score`: nullable until eligible for scoring.
- `risk_flags`: structured legal, platform, delivery, cost, privacy, security and evidence flags.
- `owner`: ULTRON or assigned core agent.
- `created_at`, `updated_at`: UTC ISO-8601 timestamps.
- `next_action`: one bounded next step.

Do not store prospect names, personal contact details, credentials, payment-card data or other unnecessary personal data in opportunity records.

### 3.2 Evidence item

Every source contribution is retained separately, including duplicates and conflicting evidence.

Required fields:
- `source_url` (HTTPS where available).
- `source_title`.
- `publisher` or source organisation.
- `observed_at` (UTC ISO-8601).
- `evidence_type` (demand, pricing, competition, feasibility, compliance, cost, etc.).
- `claim_supported`.
- `source_hash` for duplicate recognition.
- `captured_by` (agent identity).
- `verification_state` and `limitations`.

A URL alone is not proof. Preserve enough context to explain what the source supports and what it does not establish.

### 3.3 Append-only decision events

Append state changes, evidence additions, verification decisions, score changes, allocations, blockers and approvals as issue comments using a versioned event schema. Do not silently overwrite history. The current issue body is a projection of the latest state; comments retain the audit trail.

## 4. Lifecycle and eligibility

Canonical lifecycle:

`DISCOVERED → EVIDENCE_PENDING → VERIFIED → RANKED → SELECTED → BUILDING → READY_FOR_APPROVAL → LAUNCHED → MEASURING → OPTIMISING`

Terminal or holding states: `REJECTED`, `CONFLICTED`, `BLOCKED`, `PAUSED`, `CLOSED`.

Rules:
- A newly discovered candidate is never automatically considered verified.
- A candidate needs traceable source evidence and an explicit verification result.
- Material claims should be corroborated by independent sources where practical.
- Contradictory evidence must be recorded and can move the record to `CONFLICTED`.
- A legal, safety, privacy, platform, security or unbounded-cost blocker prevents selection regardless of score.
- Only `VERIFIED` records without hard blockers can be ranked for build selection.
- Selection is not permission to spend, contact, publish, register, sign, deploy or launch.
- Lifecycle transitions are allowlisted and audited. Invalid transitions fail closed.

Suggested issue labels:
- Exactly one `opportunity:<stage>` lifecycle label.
- Exactly one `agent:<capability>` assignment label only when work is allocated.
- Risk labels such as `risk:legal`, `risk:privacy`, `risk:cost`, `risk:platform`, `risk:security` where relevant.
- Do not reuse task status labels as a substitute for opportunity evidence status.

## 5. Ranking

Retain the proposed 100-point comparative model:

| Dimension | Weight |
|---|---:|
| Demonstrated customer demand | 25 |
| Revenue potential | 20 |
| Customer access | 15 |
| Competition and differentiation | 10 |
| Delivery feasibility | 10 |
| Cost/resource efficiency | 10 |
| Compliance and operational risk | 10 |
| **Total** | **100** |

Each dimension needs a documented 0–5 rubric and linked evidence. Normalise to 100 only after validation. Unknown evidence is not silently scored as positive. Keep a separate evidence-confidence field and show score explanations. Hard blockers override numerical ranking. Forecast revenue and price hypotheses must never be presented as actual results.

## 6. Hybrid research and verification flow

1. A permitted research adapter obtains source material and records provenance.
2. Optional AI analysis may extract candidate fields and propose claims/questions.
3. Deterministic validation rejects malformed, unsupported or over-broad output.
4. A verification task checks each material claim against its source and, where practical, an independent source.
5. Verification outcome and limitations are recorded as structured events.
6. The deterministic ranking engine scores eligible records only.
7. ULTRON selects a bounded number according to available agent capacity and approved resource limits.

Do not claim thousands of verified opportunities based on automated extraction. Report discovered, evidence-pending, verified, rejected and conflicted counts separately.

## 7. Agent allocation contract

Only the existing four core agent identities may be allocated work:

| Core agent | Permitted opportunity work |
|---|---|
| REVENUE | Discovery, market research, commercial qualification, customer-acquisition preparation |
| COMMERCE | Product/service definition, sourcing, pricing and delivery feasibility |
| OPERATIONS | Technical design, implementation, automation and testing |
| FINANCE_CONTROL | Unit economics, financial controls, risk checks and reconciliation review |

Each allocation is a bounded internal work order containing:
- Opportunity ID and source issue number.
- Assigned core agent and allowed operation.
- Objective and required inputs.
- Acceptance criteria and evidence expected.
- Dependencies, deadline and resource ceiling.
- Approval requirements.
- Unique work-order ID and idempotency key.

An agent may recommend a different opportunity or flag that the current priority is weak. ULTRON owns final sequencing. Agents cannot grant themselves permissions or bypass the central queue.

## 8. Financial reporting boundary

Financial integration is a later phase and starts read-only. Use separate Stripe and PayPal adapters and preserve provider-specific identifiers.

Normalised financial events must distinguish:
- Payment initiated.
- Payment succeeded/failed.
- Refund or dispute.
- Provider fee.
- Payout/settlement pending.
- Payout/settlement completed.
- Cleared funds and reconciliation status.

Use integer minor units plus ISO currency. Never infer settled funds from a successful payment event. Never merge provider accounts or business identities. Reports must separate gross receipts, fees, refunds, net receipts, cleared settlements, costs and profit by business and provider.

No create-payment, charge, refund, transfer, payout or account-setting capability is in scope for the first release.

## 9. Proposed implementation sequence

### Phase 0 — this isolated specification task
- Record architecture decisions and data contracts.
- No runtime or workflow changes.
- No merge, deployment or external integration.

### Phase 1 — registry contract and GitHub Issues adapter
- Add typed opportunity/evidence/event models.
- Add a storage protocol and GitHub Issues implementation.
- Implement deterministic opportunity IDs, idempotent create/update, evidence append and lifecycle projection.
- Add tests for duplicate creation, malformed records, pagination, concurrent updates, rate limits and invalid transitions.
- Do not alter the existing task queue until adapter tests prove compatibility.

### Phase 2 — hybrid analysis boundary
- Reuse `ai_adapter.py` and `model_policy.py`.
- Add opportunity-specific prompt/response schemas and source-grounding checks.
- Keep AI optional, advisory and unable to invoke tools or actions.
- Test disabled, missing-key, non-free model, invalid schema, secret/PII rejection and provider failure paths.

### Phase 3 — verification and ranking
- Add independent evidence checks and scoring rubrics.
- Make hard blockers override scores.
- Persist score history and reasons.

### Phase 4 — central allocation
- Convert selected opportunities into bounded work orders for the existing four agents.
- Enforce allowlists, leases, retry safety and idempotency.
- Preserve existing approval requirements.

### Phase 5 — read-only financial reporting
- Add provider adapters only after account access and scope are separately confirmed.
- Reconcile provider events and settlements.
- No live payment actions.

## 10. First isolated development task

**Task:** establish the opportunity registry contract and GitHub Issues storage adapter on a feature branch.

Initial implementation should be deliberately limited to:
1. A versioned domain model for an opportunity, evidence item and decision event.
2. A storage protocol independent of GitHub API details.
3. A GitHub Issues adapter using the existing GitHub API/queue conventions.
4. Deterministic ID and duplicate handling.
5. Tests using a fake HTTP boundary; no real GitHub writes in tests.

Do not implement AI prompts, scoring changes, agent dispatch, Stripe or PayPal in this first task. Those are subsequent phases.

### Acceptance criteria

- Existing ULTRON tests remain unchanged and pass.
- New tests demonstrate a red/green cycle for the registry behaviours.
- A duplicate submission resolves to the same canonical opportunity ID without losing new evidence.
- Malformed or source-less records are rejected.
- Lifecycle transitions outside the allowlist are rejected.
- Evidence and decision history are retained.
- API errors, rate limits and pagination are handled without losing records.
- No secrets or personal contact data are persisted.
- No external action, payment, customer contact, publication or deployment occurs.
- No merge or production deployment occurs without a separate instruction.

## 11. Rollback and release controls

- Work only on the named feature branch.
- Do not edit `main`, existing production workflows or release-gate policy as part of this task.
- Do not merge, deploy, enable scheduled workflows or connect payment accounts.
- Preserve the branch and commits as reviewable work.
- If tests fail, preserve logs and correct the underlying issue; do not weaken assertions.
- Before any later PR, run full tests and lint, inspect the diff, and report exact evidence and unresolved blockers.
- Production remains blocked until the existing `docs/CORE_RELEASE_GATE.md` requirements are independently satisfied.

## 12. Open engineering risks

- GitHub Issues may become rate-limit constrained at high discovery volume; measure before increasing throughput.
- GitHub issue search is not a transactional uniqueness constraint; deterministic IDs plus duplicate reconciliation are required.
- Comment streams need pagination and bounded event sizes.
- AI-generated summaries can hallucinate; every material claim must link back to source evidence.
- Free model availability is not guaranteed; no paid fallback is permitted.
- A GitHub Actions runner has no durable local database between runs; do not use local SQLite as the canonical registry without a persistent storage service and explicit cost/security review.
