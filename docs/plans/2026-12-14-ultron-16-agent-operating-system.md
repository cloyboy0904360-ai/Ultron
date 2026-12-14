# ULTRON 16-Agent Operating System Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement and verify a governed sixteen-agent ULTRON runtime with task coordination, handoffs, skill adapters, heartbeat monitoring and auditable outcomes.

**Architecture:** Keep the existing deterministic handlers as the safe execution core while making all sixteen identities independently addressable. Add provider-neutral runtime contracts and local persistent state first; then connect the GitHub Actions queue and optional model/skill providers through isolated adapters. No provider is represented as connected until a live integration test proves it.

**Tech Stack:** Python 3.12, pytest, Ruff, GitHub Issues/Actions, JSON/SQLite-compatible persistence, Claude Agent SDK and Codex skill-installer adapters (optional and separately configured).

## Global Constraints

- All sixteen named identities are first-class agents; the four existing groups are policy domains only.
- No paid API, subscription, credits or new spending.
- No secrets in source, issues, skills or logs.
- No autonomous spending, transfers, refunds, supplier orders, customer messages, publishing, merges or deployments.
- GitHub Actions is scheduled/event-driven, not a permanent 24/7 process.
- Deterministic execution and model-assisted execution must be explicitly distinguished.
- A task is VERIFIED only when required evidence is independently checked.
- Missing credentials, connectors, approvals or evidence produce explicit BLOCKED/AWAITING_APPROVAL states.
- Work remains on `feature/ultron-16-agent-operating-system`; no merge or production deployment.

---

### Task 1: Sixteen-agent registry and compatibility routing

**Files:**
- Create: `ultron/agent_registry.py`
- Modify: `ultron/agents.py` only if compatibility exports are needed
- Test: `tests/test_agent_registry.py`

**Interfaces:**
- `AgentDefinition(agent_id, group, capabilities, skills, allowed_tools)`
- `AGENTS: dict[str, AgentDefinition]`
- `get_agent(agent_id: str) -> AgentDefinition`
- `resolve_operation(agent_id: str, operation: str) -> str`

- [ ] **Step 1: Add failing tests** for all sixteen exact identities, group assignment, operation permission mapping, unknown agent rejection, and capability denial.
- [ ] **Step 2: Run** `pytest -q tests/test_agent_registry.py`; expected failure: registry module or required public symbols absent.
- [ ] **Step 3: Implement** immutable registry data. Map NOVA/SALES/SEO/GROWTH/CUSTOMER to the existing REVENUE handlers; PRODUCT/SOURCING/PRICING/PIXEL/OPS to COMMERCE; FORGE/PM/AUTOMATION to OPERATIONS; FINANCE/GUARDIAN/ANALYTICS to FINANCE_CONTROL. Preserve each agent's individual capability subset; do not give every group member every group permission.
- [ ] **Step 4: Run focused tests**; expected all sixteen agents resolve and denied operations raise `PermissionError`.
- [ ] **Step 5: Run** `pytest -q tests/test_agents.py tests/test_agent_registry.py`.
- [ ] **Step 6: Commit** `feat: register sixteen independent agents`.

### Task 2: Task contract, lifecycle, durable local queue and leases

**Files:**
- Create: `ultron/task_runtime.py`
- Create: `tests/test_task_runtime.py`

**Interfaces:**
- `TaskStatus` enum: READY, CLAIMED, RUNNING, HANDOFF, VERIFYING, VERIFIED, BLOCKED, AWAITING_APPROVAL, FAILED, PAUSED
- `TaskRecord` with task ID, requested agent, operation, JSON input, status, attempt, lease expiry, parent ID, evidence, timestamps.
- `TaskStore(path)`: `submit`, `claim`, `heartbeat`, `transition`, `get`, `list_ready`
- `TaskRunner(store, registry, handlers)`: `run_one(agent_id)`

- [ ] **Step 1: Add failing tests** for valid task creation, malformed payload, atomic single claim, lease expiry/reclaim, max attempts, illegal status transition, and duplicate idempotency key.
- [ ] **Step 2: Run focused tests**; expected missing API failure.
- [ ] **Step 3: Implement** a SQLite-backed store using standard-library `sqlite3`; use transactions for claims and unique idempotency keys. Store timestamps in UTC ISO format. Reclaim only expired leases, increment attempt, and preserve prior run history. Never execute unregistered operations.
- [ ] **Step 4: Run focused tests**; expected one claimant per task, duplicate submission returns existing task, and expired lease is recoverable within retry ceiling.
- [ ] **Step 5: Run** `pytest -q tests/test_task_runtime.py tests/test_agent_registry.py tests/test_agents.py`.
- [ ] **Step 6: Commit** `feat: add durable task queue and leases`.

### Task 3: Structured agent handoffs and verification evidence

**Files:**
- Create: `ultron/handoffs.py`
- Create: `tests/test_handoffs.py`

**Interfaces:**
- `HandoffRequest(parent_task_id, from_agent, to_agent, operation, input, reason)`
- `create_handoff(store, registry, request, max_hops=5) -> TaskRecord`
- `verify_task(task, required_evidence) -> VerificationResult`

- [ ] **Step 1: Add failing tests** for valid handoff, source/target permission checks, missing parent, self-handoff, repeated agent cycle, hop limit, missing evidence, and successful evidence verification.
- [ ] **Step 2: Run focused tests**; expected missing API failure.
- [ ] **Step 3: Implement** child tasks linked to parents; carry an immutable handoff trace; reject cycles and depth above five. A receiving agent must claim the child task separately. VERIFIED requires every named evidence item and an independent verifier result.
- [ ] **Step 4: Run focused tests**; expected cycles and incomplete evidence remain blocked.
- [ ] **Step 5: Run** `pytest -q tests/test_handoffs.py tests/test_task_runtime.py`.
- [ ] **Step 6: Commit** `feat: add bounded agent handoffs and evidence verification`.

### Task 4: Skill catalogue and separate provider adapters

**Files:**
- Create: `ultron/skills.py`
- Create: `config/skills/registry.json`
- Create: `tests/test_skills.py`

**Interfaces:**
- `SkillDefinition(name, provider, source, install_hint, enabled)`
- `load_skill_registry(path) -> list[SkillDefinition]`
- `validate_skill_selection(available_names, selection)`
- `ClaudeSkillConfig(cwd, setting_sources, skills)`
- `CodexInstallCommand(skill_name_or_url)`

- [ ] **Step 1: Add failing tests** for exact skill names, `"all"`, rejection of wildcard suffixes such as `docs:*`, separation of Claude/Codex provider commands, missing directories, and disabled/unavailable provider state.
- [ ] **Step 2: Run focused tests**; expected missing API failure.
- [ ] **Step 3: Implement** a provider-neutral catalogue. Claude configuration uses `setting_sources=["user","project"]` and either `"all"` or exact discovered names; Codex adapter emits the supported installer invocation as a suggestion/command but does not run shell commands or claim installation. Do not load third-party skills as trusted without review.
- [ ] **Step 4: Run focused tests**; expected wildcard rejection and provider isolation.
- [ ] **Step 5: Run** `pytest -q tests/test_skills.py`.
- [ ] **Step 6: Commit** `feat: add provider-separated skill registry`.

### Task 5: Per-agent heartbeat, watchdog and evidence ledger

**Files:**
- Create: `ultron/monitoring.py`
- Create: `tests/test_monitoring.py`

**Interfaces:**
- `Heartbeat(agent_id, run_id, status, timestamp, last_successful_task)`
- `record_heartbeat(store, heartbeat)`
- `get_health(store, agent_id, now, stale_after_seconds)`
- `RunEvidence(task_id, agent_id, attempt, started_at, finished_at, outcome, evidence_refs)`

- [ ] **Step 1: Add failing tests** for fresh heartbeat, stale heartbeat, absent heartbeat, distinct agent identity, successful-task timestamp, append-only evidence and clock boundary.
- [ ] **Step 2: Run focused tests**; expected missing API failure.
- [ ] **Step 3: Implement** heartbeat and run-evidence records in SQLite. Health is ONLINE only with a fresh heartbeat; absence/staleness is STALE or UNKNOWN, never ONLINE. A heartbeat is not proof of task success.
- [ ] **Step 4: Run focused tests**; expected all health states and evidence persistence.
- [ ] **Step 5: Run** `pytest -q tests/test_monitoring.py tests/test_task_runtime.py`.
- [ ] **Step 6: Commit** `feat: track agent heartbeat and run evidence`.

### Task 6: GitHub Actions queue adapter and watchdog workflow

**Files:**
- Create: `ultron/github_queue.py`
- Modify: `.github/workflows/agent-runtime.yml`
- Create: `.github/workflows/agent-watchdog.yml`
- Test: `tests/test_github_queue.py`

**Interfaces:**
- `parse_ultron_issue(issue) -> TaskRecord`
- `format_task_evidence(task, result) -> str`
- GitHub client injected behind a protocol; tests use a deterministic fake.

- [ ] **Step 1: Add failing tests** for exact fenced JSON parsing, issue label routing to all sixteen identities, trusted-author checks, malformed issue rejection, duplicate issue delivery, API failure and evidence formatting.
- [ ] **Step 2: Run focused tests**; expected missing API failure.
- [ ] **Step 3: Implement** least-privilege issue adapter; map each identity label directly to the registry. Scheduled jobs process bounded batches; heartbeat/watchdog jobs report stale/missing workers. Do not add write permissions for commerce actions or production deployment.
- [ ] **Step 4: Run focused tests**; expected untrusted/malformed issues are rejected without task execution.
- [ ] **Step 5: Run** `pytest -q tests/test_github_queue.py` and YAML validation.
- [ ] **Step 6: Commit** `feat: connect agent queue and watchdog workflows`.

### Task 7: End-to-end acceptance, docs and release gate

**Files:**
- Modify: `docs/AGENT_NETWORK.md`
- Modify: `docs/GITHUB_ACTIONS_RUNTIME.md`
- Modify: `README.md`
- Create: `tests/test_operating_system_e2e.py`

**Interfaces:**
- Public entrypoint: `submit_task(agent_id, operation, input, idempotency_key=None)`
- Acceptance command: `pytest -q`, `ruff check .`, `python scripts/validate_repository.py`

- [ ] **Step 1: Add failing end-to-end tests** for all sixteen agent dispatches, multi-agent handoff, failure recovery, stale heartbeat and approval-gated operation.
- [ ] **Step 2: Run focused tests**; expected failures until components are connected.
- [ ] **Step 3: Wire the public entrypoint** and document local setup, GitHub Actions limits, optional provider setup, heartbeat interpretation, and operator recovery.
- [ ] **Step 4: Run full tests and lint**; expected all tests and repository validation pass.
- [ ] **Step 5: Verify CI** on the feature branch and inspect every job/log. If external GitHub Actions permissions or secrets are unavailable, record the precise blocked gate.
- [ ] **Step 6: Commit** `test: verify sixteen-agent operating system end to end`.

## Explicitly unresolved external gates

- GitHub Actions workflow execution and repository permissions must be verified on the branch; a commit alone is not proof of CI.
- A continuously resident 24/7 process requires hosting beyond scheduled GitHub Actions; no always-on hosting is assumed or provisioned.
- Claude model access, Codex execution, Composio, Make, and other external connectors are not declared connected until authorized credentials and live read-only smoke tests exist.
- Live agent-to-agent reasoning requires a configured inference provider. The deterministic runtime can route tasks and handoffs without pretending to reason like an LLM.
- Production merge, deployment, account modifications and external side effects remain separate approval gates.
