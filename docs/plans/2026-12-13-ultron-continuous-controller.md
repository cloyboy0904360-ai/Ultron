# ULTRON Continuous Controller Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the existing sixteen-role task runner into a safely recurring, coordinated operating loop with durable task state, shared evidence and observable recovery.

**Architecture:** Keep GitHub Issues as the durable queue and audit trail because the current runner is GitHub Actions-based and the hosted runner filesystem is ephemeral. Add a single controller module that coordinates bounded cycles, shared task/evidence references and health state; keep the existing role allowlists as the authority boundary. Use GitHub Actions scheduling and event triggers for recurrence, while clearly distinguishing scheduled automation from a permanently resident 24/7 process.

**Tech Stack:** Python 3.12, standard library, GitHub Issues/REST API, GitHub Actions, pytest, Ruff, existing Composio SDK boundary.

## Global Constraints

- Preserve the sixteen roles: NOVA, FORGE, SALES, SEO, OPS, FINANCE, PIXEL, GUARDIAN, PM, PRODUCT, SOURCING, PRICING, CUSTOMER, GROWTH, ANALYTICS and AUTOMATION.
- Include Tiny Harbour Shopify, eBay Scottish Pride 369, Stripe, Make, Composio, GitHub and Gmail in the eventual approved integration scope. Exclude the Scottish Pride Shopify store.
- No paid services, AI credits, subscriptions, ads, supplier pre-funding or spend without separate approval.
- No sending customer messages, publishing listings, changing prices, placing supplier orders, dispatching goods, issuing refunds, transferring money or changing account settings without specific approval.
- Fail closed when evidence, permissions, provider responses or task state are uncertain.
- Keep secrets out of source, issues, comments, logs and chat. Use authorised secret storage and connection flows.
- A role handler test is not evidence of an AI-powered agent, external connection, live sale, payment, shipment or delivery.
- Report status using READY / RUNNING / VERIFIED / BLOCKED / AWAITING APPROVAL / FAILED / PAUSED / NOT VERIFIED / ACCESS UNAVAILABLE.
- Preserve the evidence chain: CORRECT → COMPLETE → CONNECTED → WORKING → LIVE → MEASURED → EVIDENCE CAPTURED.

---

### Task 1: Add a bounded central controller and lifecycle contract

**Files:**
- Create: `ultron/controller.py`
- Create: `tests/test_controller.py`
- Modify: `ultron/github_queue.py` only if the controller requires a narrowly scoped queue operation.
- Test: `tests/test_controller.py`

**Interfaces:**
- Consumes: `GitHubQueue.list_issues(agent, status)`, `GitHubQueue.comments(issue_number)`, `GitHubQueue.add_comment(issue_number, body)`, `GitHubQueue.set_status(issue, status)`, and `AGENT_OPERATIONS`.
- Produces: `Controller(queue, agents=AGENT_OPERATIONS).run_cycle(max_tasks_per_agent=1) -> dict`; `Controller.health() -> dict`.
- A cycle is bounded: each registered agent is considered once, at most one task is processed per agent, and the method returns a structured summary rather than looping indefinitely inside one runner.

- [ ] **Step 1: Add the focused failing test**

Test that a cycle considers all sixteen registered roles in stable order, processes no more than one task per role, returns per-role IDLE/COMPLETED/BLOCKED/FAILED outcomes, and continues to later roles when one role raises a recoverable queue/worker error. Test that an invalid agent roster is rejected before any queue operation.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_controller.py`

Expected: import or missing-interface failure proving the controller contract does not exist yet.

- [ ] **Step 3: Implement the minimum behavior**

Create a controller that invokes one `AgentWorker` per registered role, catches only explicitly recoverable per-agent failures, records cycle start/end timestamps and a unique cycle ID, and returns a structured summary. Do not add an unbounded while-loop, parallel execution or new commerce permissions.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_controller.py`

Expected: all controller lifecycle, roster, bounded-work and per-agent failure-isolation assertions pass.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/test_worker.py tests/test_github_queue.py tests/test_controller.py`

Expected: existing worker/queue behavior remains intact and the controller tests pass.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/controller.py tests/test_controller.py
git commit -m "feat: add bounded ULTRON controller"
```

### Task 2: Add shared knowledge and cross-agent handover evidence

**Files:**
- Create: `ultron/knowledge.py`
- Create: `tests/test_knowledge.py`
- Modify: `ultron/worker.py` to attach shared-evidence references to task results without changing the task operation allowlist.
- Test: `tests/test_knowledge.py`

**Interfaces:**
- Consumes: `GitHubQueue.comments(issue_number)` and `GitHubQueue.add_comment(issue_number, body)`.
- Produces: `KnowledgeStore(queue).append(issue_number, agent, kind, payload) -> dict` and `KnowledgeStore.read(issue_number, kind=None) -> list[dict]`.
- Evidence records include schema version, agent, kind, timestamp and payload; the issue comment remains the durable source of truth.

- [ ] **Step 1: Add the focused failing test**

Test that a valid handover is serialised as a marked JSON record, can be read back with its originating agent and kind, unrelated comments are ignored, malformed records are skipped without hiding valid records, and records for another issue are never returned.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_knowledge.py`

Expected: import or missing-interface failure proving the shared evidence store does not exist yet.

- [ ] **Step 3: Implement the minimum behavior**

Implement a GitHub-comment-backed append/read store using a versioned marker. Do not store credentials, personal customer data, payment details or secrets. Add worker evidence references only; do not allow one agent to execute another agent's operation.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_knowledge.py`

Expected: all round-trip, filtering and malformed-record assertions pass.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/test_worker.py tests/test_github_queue.py tests/test_knowledge.py`

Expected: worker evidence remains structured and existing role permission tests remain unchanged.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/knowledge.py ultron/worker.py tests/test_knowledge.py
git commit -m "feat: add shared agent handover evidence"
```

### Task 3: Wire the recurring controller cycle and operational health evidence

**Files:**
- Modify: `.github/workflows/agent-runtime.yml`
- Modify: `ultron/worker.py` only if required to expose a controller command while preserving the existing single-agent command.
- Modify: `docs/AGENT_NETWORK.md`
- Modify: `docs/CORE_RELEASE_GATE.md`
- Test: `tests/test_controller.py` and workflow policy checks in the existing validation suite.

**Interfaces:**
- Consumes: `Controller.run_cycle()`, the existing GitHub Actions workflow permissions and the existing issue-based queue.
- Produces: a bounded scheduled/event-triggered controller cycle, per-cycle health summary and updated release-gate evidence.
- Scheduled execution is best-effort and may be delayed or disabled by GitHub; it is not a continuously resident process.

- [ ] **Step 1: Add the focused failing test**

Add tests for the controller CLI selection and workflow policy: the controller mode invokes one bounded cycle; the legacy `--agent` mode remains supported; no workflow permission expands beyond contents read and issues write; and the workflow retains manual dispatch and trusted issue event filters.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_controller.py`

Expected: the new CLI/workflow contract fails before implementation.

- [ ] **Step 3: Implement the minimum behavior**

Wire the controller mode into the runtime and set a best-effort recurring schedule no more frequent than GitHub's supported schedule interval. Keep per-agent concurrency, fail-fast disabled, bounded job timeouts, least-privilege permissions and manual dispatch. Do not activate Shopify, eBay, Stripe, Gmail or supplier write actions in this workflow.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_controller.py`

Expected: controller CLI and policy assertions pass.

- [ ] **Step 5: Run the affected integration check**

Run: `ruff check . && pytest -q && python scripts/validate_repository.py`

Expected: zero lint errors, all tests pass, repository policy validation passes. Then inspect the actual GitHub Actions run and logs before marking the recurring cycle WORKING.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add .github/workflows/agent-runtime.yml ultron/worker.py docs/AGENT_NETWORK.md docs/CORE_RELEASE_GATE.md tests/test_controller.py
git commit -m "feat: run ULTRON coordinated recurring cycles"
```

## Unresolved external decisions

- **AI reasoning provider:** no approved zero-cost model/API provider is currently evidenced. The controller can coordinate the existing deterministic workers, but cannot honestly be called 16 AI reasoning agents until a provider is selected, authorised, cost-verified and connected.
- **Composio credentials and connected accounts:** the repository documents a required API key; do not add credentials to source or request them in chat. Verify the authorised Composio connection and account scopes through the platform's secure authorisation flow.
- **Make scenario activation:** the inspected Make team has no scenarios. Create and enable a scenario only after its exact trigger, permissions, cost and rollback have been verified.
- **Commerce write permissions:** Shopify, eBay, Stripe and Gmail integrations remain read-only/draft-only until separately authorised by the user.
- **True always-on hosting:** GitHub Actions provides best-effort scheduled cycles, not a guaranteed resident 24/7 process. A different host would require a verified free tier and explicit approval before activation.
