# Six Specialist Agent Runtime Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn NOVA, FORGE, SALES, OPS, FINANCE and PIXEL into six separately identified, queue-routed, auditable specialist task roles while retaining ULTRON's approval and zero-upfront controls.

**Architecture:** Keep the existing GitHub Issues queue as the source of truth, but give each specialist a unique agent identity, label, allowed operations and execution record. Make receives lifecycle events through a dedicated webhook and stores append-only task event records separately from heartbeat records. The AI adapter remains opt-in and must fail closed unless a fresh provider credential is configured and a catalogue check proves the selected model's input and output prices are both zero.

**Tech Stack:** Python 3.12, GitHub Issues and Actions, pytest, Make webhooks and data stores, existing OpenRouter adapter.

## Global Constraints

- Zero upfront cost. Never select or fall back to a paid model.
- Never reuse credentials previously pasted into chat. Do not print, log or commit credentials.
- No external messages, purchases, registrations, terms acceptance, publishing, payments, transfers, refunds, merges or deployments.
- Preserve PR #100 and its source branch. Work on `feature/six-specialist-agent-runtime`, based on `feature/autonomous-task-execution`.
- GitHub Issues remain the task queue and source of task state.
- Each task must carry exactly one specialist identity and one lifecycle status.
- Synthetic test inputs only; no personal, customer, payment or account data.
- A successful deterministic test is not evidence that live AI inference is enabled.
- Do not activate a Make webhook workflow until its event payload has been observed and mappings verified.
- Do not merge or deploy this branch.

---

### Task 1: Specialist identity registry and routing

**Files:**
- Modify: `ultron/agents.py`
- Modify: `ultron/worker.py`
- Modify: `.github/workflows/agent-runtime.yml`
- Test: `tests/test_agents.py`
- Test: `tests/test_worker.py`

**Interfaces:**
- Six canonical specialist IDs: `nova`, `forge`, `sales`, `ops`, `finance`, `pixel`.
- Six canonical labels: `agent:nova`, `agent:forge`, `agent:sales`, `agent:ops`, `agent:finance`, `agent:pixel`.
- Specialist registry entries expose `id`, `name`, `mission`, `operations`, and `core_agent`.
- Queue selection must use the canonical specialist label; legacy labels may be mapped only through an explicit compatibility table.
- Worker constructor accepts a specialist ID and resolves its core permission boundary.

- [ ] **Step 1: Add focused failing tests**

Test that all six identities exist, each maps to one queue label and one core permission boundary, duplicate or unknown specialist labels are rejected, and a specialist cannot execute another specialist's operation.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_agents.py tests/test_worker.py`

Expected: failures demonstrate that the six specialist identities are not accepted as worker identities and are not independently routed.

- [ ] **Step 3: Implement the minimum behavior**

Create a canonical specialist registry. Give each role a narrow operation allowlist. Map NOVA and SALES to REVENUE; FORGE and OPS to OPERATIONS; FINANCE to FINANCE_CONTROL; PIXEL to COMMERCE. Change queue filtering to require the exact specialist label and lifecycle label. Update workflow dispatch so the selected specialist identity is passed through to the worker without collapsing it before task selection.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_agents.py tests/test_worker.py`

Expected: all six registry, queue-routing and cross-role denial tests pass.

- [ ] **Step 5: Run affected integration checks**

Run: `ruff check ultron tests`

Expected: no lint errors.

- [ ] **Step 6: Commit the passing deliverable**

Commit message: `feat: add six specialist identities and queue routing`.

### Task 2: Task lifecycle records and six synthetic smoke tasks

**Files:**
- Modify: `ultron/worker.py`
- Modify: `ultron/github_queue.py`
- Create: `ultron/task_events.py`
- Test: `tests/test_task_events.py`
- Test: `tests/test_worker.py`

**Interfaces:**
- Event schema: `schema_version`, `event_type`, `agent_id`, `task_id`, `run_id`, `attempt`, `timestamp`, `status`, `result_summary`, `evidence_ref`, `error_type`.
- Event types: `TASK_STARTED`, `TASK_COMPLETED`, `TASK_BLOCKED`, `TASK_FAILED`.
- Each run has a stable task ID, unique run ID, bounded attempt count and privacy-screened evidence.
- The worker returns a structured result with the specialist identity preserved.

- [ ] **Step 1: Add focused failing tests**

Test that each of the six roles records a start event and exactly one terminal event; success, blocked and failure states are distinguished; run IDs are retained; sensitive strings are withheld; and no event claims an external action occurred.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_task_events.py tests/test_worker.py`

Expected: tests fail because there is no canonical task-event schema or six-role lifecycle output.

- [ ] **Step 3: Implement the minimum behavior**

Add a side-effect-free event builder and emit lifecycle events at task acquisition, successful completion, blocked outcome and exception handling. Preserve GitHub issue comments as the durable task record. Add six deterministic synthetic smoke-task fixtures using only non-sensitive sample inputs.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_task_events.py tests/test_worker.py`

Expected: all lifecycle and six synthetic role tests pass, with no network calls or external actions.

- [ ] **Step 5: Run affected integration checks**

Run: `pytest -q`

Expected: existing tests and new specialist lifecycle tests pass.

- [ ] **Step 6: Commit the passing deliverable**

Commit message: `feat: record specialist task lifecycle evidence`.

### Task 3: Make task-event intake and evidence store

**Files:**
- Modify: `ultron/worker.py`
- Modify: `.github/workflows/agent-runtime.yml`
- Create: `docs/MAKE_TASK_EVENTS.md`
- Make resources: dedicated task-event data store and dedicated webhook scenario; leave the existing heartbeat scenario and data store unchanged.

**Interfaces:**
- Worker posts a JSON event to a dedicated Make webhook URL stored only as `ULTRON_TASK_EVENTS_WEBHOOK_URL`.
- Make data records are keyed by a unique event ID, not by agent alone, so event history is append-only.
- Each record stores the lifecycle fields from Task 2 plus repository and workflow run reference.
- Webhook responses must acknowledge receipt; failed delivery is recorded as a delivery failure and does not erase the GitHub issue evidence.

- [ ] **Step 1: Add focused failing tests**

Test webhook payload serialization, HTTPS endpoint validation, secret redaction, event delivery retry bounds, permanent failure handling and preservation of the GitHub evidence when Make is unavailable.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_task_events.py tests/test_worker.py`

Expected: tests fail because the worker only sends heartbeat payloads and has no task-event delivery interface.

- [ ] **Step 3: Implement the minimum behavior**

Add a dedicated task-event sender. Configure a separate Make data store and webhook scenario with start/result/failure event fields. Keep the current heartbeat scenario intact. Capture a real synthetic webhook sample before adding downstream field mappings; inspect the stored record and execution result before enabling the scenario.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_task_events.py tests/test_worker.py`

Expected: mocked webhook tests pass, retries are bounded, and no credential appears in errors.

- [ ] **Step 5: Run affected integration checks**

Run: `ruff check ultron tests && pytest -q`

Expected: lint and full test suite pass. Separately verify Make's recorded event count and sample field values from a real synthetic test event.

- [ ] **Step 6: Commit the passing deliverable**

Commit message: `feat: send auditable task events to Make`.

### Task 4: Zero-cost AI provider gate and end-to-end acceptance

**Files:**
- Modify: `ultron/ai_adapter.py`
- Modify: `ultron/model_policy.py`
- Modify: `ultron/worker.py`
- Test: `tests/test_ai_adapter.py`
- Test: `tests/test_model_policy.py`
- Test: `tests/test_worker.py`
- Modify: `docs/AGENT_NETWORK.md`
- Modify: `docs/GITHUB_ACTIONS_RUNTIME.md`

**Interfaces:**
- AI inference requires `ULTRON_AI_ENABLED=true`, a fresh `OPENROUTER_API_KEY` secret and an explicit `ULTRON_OPENROUTER_FREE_MODELS` allowlist.
- Model selection must verify the exact catalogue entry and both prompt and completion prices are numerically zero on every run.
- No automatic paid-model fallback is permitted.
- AI results remain `NOT_VERIFIED` until independently checked against cited primary sources.
- Six acceptance records must include specialist ID, queue task ID, run ID, task events, actual output and test result.

- [ ] **Step 1: Add focused failing tests**

Test disabled-by-default behaviour, missing credentials, missing allowlist, absent model, malformed pricing, non-zero input price, non-zero output price, valid zero-price model, no fallback and per-specialist profile authorization.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_ai_adapter.py tests/test_model_policy.py`

Expected: any missing guard or unsafe fallback is exposed by a focused failing assertion.

- [ ] **Step 3: Implement the minimum behavior**

Keep AI disabled unless the repository owner configures a fresh secret and explicit free-model allowlist in GitHub settings. Do not create or change secrets through this implementation. Use the existing fail-closed adapter and strengthen tests for the no-paid-fallback guarantee. Run the six deterministic smoke tasks independently of AI; attempt live AI verification only after the owner has configured the required settings.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_ai_adapter.py tests/test_model_policy.py tests/test_worker.py`

Expected: all provider policy and specialist authorization tests pass; without credentials the provider reports a blocked state without making an inference request.

- [ ] **Step 5: Run affected integration checks**

Run: `ruff check . && pytest -q && python scripts/validate_repository.py`

Expected: all repository checks pass. Inspect six GitHub task execution records and corresponding Make event records. Mark each role VERIFIED only when its own test output and event evidence are present. Report AI provider state separately as VERIFIED, BLOCKED or NOT VERIFIED.

- [ ] **Step 6: Commit the passing deliverable**

Commit message: `test: verify six specialist runtime and free AI policy`.

---

## Unresolved external prerequisites

- A fresh OpenRouter credential must be added by the repository owner as a GitHub Actions secret; it is not part of this code change.
- The owner must set the free-model allowlist and enable AI only after confirming the provider account has no paid billing route or paid fallback.
- The Make webhook must be created and its first synthetic payload inspected before downstream field mapping and activation.
- No PR merge or production deployment is included in this plan.
