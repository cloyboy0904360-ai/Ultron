# ULTRON Full Organisation Architecture

**Release stage:** Department registry and governance contract (initial implementation).
**Canonical controller:** `cloyboy0904360-ai/Ultron`.
**Runtime truth:** Four deterministic GitHub Actions workers exist today. The fourteen departments below are specialist ownership domains mapped onto those workers; they are not fourteen independently running LLM processes.

## Organisation

ULTRON CORE remains the central command, prioritisation, permission and evidence authority. Four existing runtime workers execute bounded tasks:

- REVENUE: opportunity intelligence, sales, market intelligence, customer support and scouting.
- COMMERCE: creative production and content distribution.
- OPERATIONS: software engineering and business operations.
- FINANCE_CONTROL: financial intelligence, security, independent verification, legal/compliance research and analytics.

Fourteen separately addressable departments are defined in `config/agents/department_registry.json`: NOVA, FORGE, SALES, OPS, FINANCE, PIXEL, SENTINEL, AUDITOR, LEGAL, ATLAS, SUPPORT, DATA, SCOUT and PUBLISHER.

The mapping is intentionally many-to-one until each department has its own isolated execution contract, model policy, tests, telemetry and recovery controls.

## Agent operating contract

Every task must have:
1. A named department and accountable runtime owner.
2. A bounded objective, inputs, expected output and acceptance criteria.
3. Source evidence and freshness information where factual claims are involved.
4. A permission check before tools or external systems are accessed.
5. A separate AUDITOR check for consequential outputs.
6. An explicit status: READY, RUNNING, VERIFIED, BLOCKED, AWAITING_APPROVAL, FAILED or NOT_VERIFIED.

An agent cannot approve its own work. Missing evidence means NOT_VERIFIED, not success.

## Model and framework strategy

The existing OpenRouter adapter is opt-in and validates zero prompt/completion prices for the allowlisted model before inference. It requires an API key and is not a local model runtime. AI remains disabled by default.

Ollama is the local-inference candidate, subject to hardware and local installation verification. Agno AgentOS and LangGraph are candidates for agent runtime and durable orchestration. Pydantic AI is a candidate for typed interfaces. OpenHands is a candidate for isolated coding work. MCP remains the tool integration pattern; A2A is a future inter-agent protocol candidate.

These frameworks are recorded as candidates, not installed or active dependencies. No paid model fallback, API credit purchase, subscription or new external account is permitted.

## Release and deployment boundaries

The current GitHub Actions deploy workflow has a manual staging/production selector but its deployment step is a placeholder. No production target, deploy command, backup operation or rollback implementation is configured. Consequently this registry can be merged and CI-validated, but it cannot be represented as a live production deployment.

Next release gates:
- Run fresh CI and security checks on this change.
- Add isolated execution contracts and tests for departments before claiming independent autonomy.
- Integrate a local model adapter and test on actual available hardware.
- Repair and verify the security workflow.
- Configure a real staging target, backup and rollback path.
- Run staging acceptance tests.
- Obtain a separate release-specific approval before production promotion.

## External-action policy

No spending, subscriptions, purchases, payments, refunds, transfers, legal attestations, account changes, new platform connections or unapproved external communications. Existing standing authorisations remain limited to their documented channel and scope. All other external actions are draft-only until approved.
