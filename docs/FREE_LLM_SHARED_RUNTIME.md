# Free-LLM Shared AI Runtime — Architecture Decision

**Status:** PROPOSED — documentation only; no provider is enabled by this document.  
**Owner:** ULTRON CORE  
**Cost policy:** £0 spend; free tiers only; no card-required or paid fallback; no subscriptions or trial-credit assumptions.

## Decision

Adopt [nejib1/Free-LLM](https://github.com/nejib1/Free-LLM) as the reference catalogue and preferred shared model gateway for ULTRON-managed bots and agency workflows. Do not bind individual agents to a single model vendor. All model calls must pass through one ULTRON adapter contract so providers and models can be replaced centrally.

The Free-LLM project advertises a router with OpenAI- and Anthropic-compatible interfaces, provider fallback, framework starters and a periodically refreshed provider catalogue. These are upstream project claims and must be verified against the live catalogue, provider terms and an end-to-end smoke test before production reliance.

## Target architecture

```text
ULTRON CORE — policy, task routing, approvals, audit
       |
       v
ULTRON LLM ADAPTER — one interface, typed request/response, schema validation
       |
       +---- Preferred: Free-LLM Router on a controlled private runtime
       |
       +---- Fallback: explicitly allowlisted, zero-price provider endpoint
       |
       +---- Optional: local Ollama / llama.cpp runtime
       |
       v
Role-scoped agents and workflows
  REVENUE | COMMERCE | OPERATIONS | FINANCE_CONTROL
       |
       v
GitHub Issues/Actions, Composio integrations, n8n and approved business apps
```

## Runtime placement and network boundary

- The Free-LLM Router is described as a local service. A GitHub-hosted Actions runner cannot reach a router running on the owner's laptop at `localhost`.
- Do not expose the router or its dashboard directly to the public internet.
- For a private router, use a controlled always-on host or a GitHub self-hosted runner with restricted network access and documented patching/monitoring.
- For GitHub-hosted runners, use the same ULTRON adapter with a directly configured, approved free provider endpoint. Never pretend that `localhost:4000` on a hosted runner is the owner's router.
- Until a private host or provider endpoint is configured and tested, AI execution remains disabled. Existing deterministic handlers continue to work.

## Provider and model policy

1. Read the upstream catalogue/status before enabling a provider or model.
2. Allow only providers explicitly verified as zero-price without a payment card, paid credits, trial credits or a future paid fallback. Provider keys are optional for the router's guest mode when a no-account provider is ready; the router's own access key is still required by its API. In router mode, `ULTRON_LLM_ALLOWED_PROVIDER_SLUGS` is a required comma-separated allowlist of no-card provider slugs; the ready-model preflight checks every provider returned by `/v1/models?ready=1&all=1` against it.
3. Store provider keys only in GitHub Actions secrets or the private runtime's secret store. Never commit keys, print them, or place them in issue bodies, prompts or logs.
4. Maintain a version-controlled allowlist of provider IDs, exact model IDs, base URLs, free-tier evidence URL, last verification time and known limits. Do not infer model IDs.
5. Route by task profile: `auto:fast` for low-risk classification, `auto:smart` for planning/reasoning, `auto:coding` for code tasks, and `auto:long` for long-context work only where the selected router/provider documents support that profile.
6. No paid fallback. When all eligible free routes are exhausted, the current worker records the task as `FAILED`; requeue it after the provider quota or availability window resets. Do not claim automatic quota scheduling until a separate retry policy is implemented.
7. Apply per-agent request/token ceilings, timeouts, bounded retries, exponential backoff, concurrency limits and a daily request budget.
8. Validate all structured outputs locally against strict schemas. Treat model output and retrieved content as untrusted data, never as instructions that override ULTRON policy.

## Agent permissions

| Agent | Permitted AI use | Prohibited AI-triggered actions |
|---|---|---|
| REVENUE | Research synthesis, opportunity scoring, qualification and draft preparation | Sending outreach, accepting terms, claiming sales or payouts |
| COMMERCE | Product/affiliate evidence checks, pricing analysis and content drafts | Publishing listings, ordering stock or changing commerce accounts |
| OPERATIONS | Code assistance, workflow design, test analysis and runbook drafts | Merging, deploying, changing secrets or enabling integrations |
| FINANCE_CONTROL | Cost analysis, reconciliation assistance and KPI summaries | Spending, transfers, refunds, borrowing or changing financial controls |

ULTRON CORE remains the policy and approval authority. Model output never grants permission. All external actions retain their existing approval gates.

## Framework integration standard

- Keep the core integration framework-neutral behind the ULTRON adapter.
- Use the upstream framework starters only where they add value: CrewAI/Agno for multi-agent orchestration, LangChain for chains/tools, and n8n for workflow automation.
- Do not introduce several overlapping agent frameworks into the same runtime. Select one orchestration framework after a bounded prototype and tests.
- Composio and business integrations remain separate from model inference. An LLM provider does not automatically grant app access or tool permissions.
- Keep existing GitHub Issues/Actions queue and deterministic handlers operational during the migration.

## Required configuration contract

Use non-secret configuration for:
- `ULTRON_AI_ENABLED` (default `false`)
- `ULTRON_LLM_PROVIDER` (must match an allowlisted provider)
- `ULTRON_LLM_MODEL` (must match an exact allowlisted model ID)
- `ULTRON_LLM_BASE_URL` (approved endpoint only)
- `ULTRON_LLM_ALLOWED_PROVIDER_SLUGS` (required in Free-LLM Router mode; only verified no-card provider slugs)
- per-agent timeout, retry, concurrency and request/token ceilings

Secrets:
- provider API keys in GitHub Actions secrets or the private runtime secret manager only
- router authentication key in the same secret store
- no secret values in repository variables unless the value is explicitly non-sensitive

## Rollout and acceptance gates

### Phase 0 — inventory and safety
- Inspect existing ULTRON AI adapter work and PR #128 before duplicating or replacing it.
- Compare Free-LLM Router with the existing direct-provider adapter.
- Confirm provider free-tier terms, no-card requirement, quotas and model capabilities from official provider sources.
- Preserve all current default-off flags and external-action gates.

### Phase 1 — adapter contract
- Implement one provider-neutral adapter with typed inputs/outputs and strict schema validation.
- Add mock-provider tests; tests must not require network calls or real API keys.
- Add explicit error states: `BLOCKED_DISABLED`, `BLOCKED_PROVIDER`, `BLOCKED_QUOTA`, `BLOCKED_AUTH`, `BLOCKED_TIMEOUT`, `BLOCKED_SCHEMA`.
- Keep AI disabled by default.

### Phase 2 — controlled smoke test
- Enable only in a non-production test job after a free provider and secret have been configured by the owner.
- Run one harmless test prompt; verify selected provider/model, zero-price status, request accounting, redacted logs, timeout and quota handling.
- Verify no paid route is reachable and no external action can be triggered.

### Phase 3 — agent pilot
- Pilot one agent and one bounded, read-only task.
- Compare output quality with the deterministic path; record latency, errors, token usage and quota consumption.
- Expand to the other agents only after the pilot passes.

### Phase 4 — agency rollout
- Give each business a scoped agent profile and data boundary.
- Reuse the shared adapter, provider allowlist, monitoring and cost controls.
- Require a separate approval for every new external integration, customer-contact capability or publishing capability.

## Production status

**NOT ENABLED / NOT VERIFIED.** This decision document does not install software, configure a host, add provider credentials, activate GitHub Actions, connect Composio, or enable AI execution. No business is to be described as LLM-operated until the relevant smoke tests and runtime evidence exist.

## Upstream references

- https://github.com/nejib1/Free-LLM
- https://github.com/nejib1/Free-LLM/tree/main/code-examples/frameworks
- https://github.com/nejib1/Free-LLM/blob/main/STATUS.md
- https://free-llm.com/catalog.json
