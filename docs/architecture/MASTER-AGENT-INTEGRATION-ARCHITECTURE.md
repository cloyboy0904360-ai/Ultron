# ULTRON Master Agent Integration Architecture

**Status:** Proposed architecture, isolated branch; not production-approved  
**Date:** 2026-12-28  
**Public source of truth:** `cloyboy0904360-ai/Ultron`  
**Private operations centre:** `cloyboy0904360-ai/Ultron-2`

## Purpose

Define the shared, provider-neutral code and contracts for ULTRON's agent network. The public repository contains reusable code, interfaces, documentation, examples, and non-sensitive test fixtures. The private repository owns operational configuration, credentials, task state, approval records, and deployment-specific settings.

## System boundaries

1. **Public ULTRON** — shared agent protocol, provider adapters that contain no credentials, MCP client interfaces, skill contracts, reusable workflow templates, test fixtures, documentation, and release artefacts suitable for public distribution.
2. **Private ULTRON-2** — command and operations centre: task orchestration, agent assignments, permission policies, approvals, operational telemetry, persistent execution ledger, secrets references, and private deployment configuration.
3. **OneMaster-MCP** — tool connectivity layer. Exposes registered tools through explicit schemas and scoped permissions; it does not own ULTRON's business priorities or approval policy.
4. **CortexPrism-Cloud** — isolated runtime and gateway research. No production routing until deployment, authentication, tenant isolation, and cost controls are verified.
5. **Open-ai-LLM / awesome-freellm-apis** — research inputs only. Provider entries are candidates, not trusted runtime configuration.
6. **omo-dori-mode-experimental** — experimental agent coordination; isolated from production until evaluated.

## Control-plane flow

`User / approved trigger -> ULTRON-2 policy gate -> task ledger -> agent router -> provider-neutral model interface and/or OneMaster-MCP -> result validation -> evidence record -> approval gate -> permitted action`

The public repository supplies shared interfaces and implementation packages. The private operations centre configures and operates them.

## Shared contracts

- `TaskEnvelope`: task_id, objective, requester, priority, created_at, deadline, allowed_tools, data_classification, approval_requirement.
- `AgentManifest`: agent_id, role, capabilities, model_policy, tool_allowlist, input_schema, output_schema, timeout, retry_policy.
- `ModelRequest`: task_id, provider_id, model_id, messages, response_format, max_output_tokens, deadline, data_classification.
- `ModelResult`: status, provider_id, model_id, output, usage, latency_ms, request_id, error_code.
- `ToolInvocation`: tool_id, arguments, permission_scope, approval_ticket, idempotency_key.
- `EvidenceRecord`: task_id, status, timestamp, source, artifact_ref, verification_method, verifier, notes.

Status values: `READY`, `RUNNING`, `VERIFIED`, `BLOCKED`, `NOT VERIFIED`.

## Agent responsibilities

- **COMMAND** — prioritisation, task decomposition, assignment, and reporting; cannot bypass policy.
- **RESEARCH** — public-source research and evidence extraction; cannot publish or alter production.
- **MODEL-ROUTER** — selects only providers on the private allowlist; enforces budget and data-classification rules.
- **MCP-TOOL-AGENT** — invokes registered tools within the granted scope.
- **BUILDER** — implements changes on isolated branches and supplies tests.
- **SECURITY** — reviews permissions, secrets handling, dependency and supply-chain risks.
- **QA-VERIFIER** — runs checks and records reproducible evidence; cannot approve its own restricted action.
- **REVENUE-OPS** — prepares approved affiliate/content tasks; publishing remains approval-gated.
- **REPORTER** — emits concise status and blocker summaries.

These are role contracts, not a claim that independent agents are already deployed.

## LLM provider policy

- A single provider-neutral adapter interface is used by all agents.
- Providers and model IDs must be explicitly allowlisted in private configuration.
- Free-tier or promotional credit eligibility, balance, expiry, rate limits, data handling, and licensing must be verified per account.
- Local inference is preferred where suitable hardware exists and operating cost is confirmed.
- No paid fallback, automatic top-up, subscription, or metered request is permitted.
- Stop requests before a known free allowance is exceeded. If the allowance cannot be measured, enforce a conservative request cap and require review.
- Do not send secrets, credentials, sensitive personal data, or private business records to unapproved hosted models.

## Security and approval model

- Public code must never contain tokens, credentials, private logs, customer data, or private environment files.
- Secrets are stored only in approved secret stores and injected at runtime.
- Every tool invocation is checked against agent role, task scope, data classification, and approval requirement.
- Agents cannot grant themselves permissions or approve their own restricted actions.
- External publishing, purchases, payments, trading, production deployment, and destructive operations require explicit human approval.
- Production repositories and deployments remain unchanged during this architecture phase.
- Draft pull requests only; no automatic merge.

## 24-hour operating cycle

1. Inventory repositories, branches, workflows, integrations, and open changes.
2. Map existing implementations to the shared contracts; identify duplication before writing replacements.
3. Validate model-provider claims, licensing, credit terms, rate limits, and data policies.
4. Map MCP tools to schemas, scopes, and approval classes.
5. Connect role manifests to the private task router in an isolated test environment.
6. Verify secrets boundaries, least privilege, and no-cost enforcement.
7. Run available local and free CI checks; report any private-runner or quota blockers.
8. Prepare draft pull requests with evidence, test results, and rollback notes.

A 24-hour schedule is a planned operating window, not an assertion of unattended background execution.

## Acceptance criteria

- Public and private responsibilities are separated and documented.
- All provider calls pass through one adapter interface and an explicit allowlist.
- All tool calls pass through a permission and approval gate.
- Task and evidence records share stable identifiers.
- Free-tier limits are enforced; paid fallback is impossible by default.
- Public artefacts contain no private data or credentials.
- CI results are recorded as verified, blocked, or not verified with logs or links.
- No production deployment or external publishing occurs in the architecture phase.

## Rollout sequence

1. Architecture and repository inventory.
2. Contract tests and provider adapter interface.
3. Provider adapters, one at a time, starting with a verified free test allowance.
4. MCP registry and permission middleware.
5. Private task router and durable evidence ledger.
6. Agent role execution and scheduling.
7. Security review, operational acceptance, and explicit production approval.

## Open decisions

- Confirm whether the user's phrase “photo repository” meant “core repository”, or whether a separate image/media asset repository is intended. No image repository or photo-processing pipeline is created by this design.
- Confirm the hosting/runtime target for ULTRON-2 and the available hardware for local inference.
- Confirm which provider accounts and free-credit entitlements are actually available.
- Confirm data-retention periods and which operational logs may be public.
