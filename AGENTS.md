# ULTRON Agent Entry Point

**Mandatory for every AI agent, coding assistant, worker, scheduled job and future workflow in this repository.**

Before acting, read and obey:

1. [The ULTRON Core Operating Protocol](docs/GLOBAL_AGENT_OPERATING_STANDARD.md) — the single version-controlled source of truth for operating rules, tools, approvals, evidence and task progression.
2. The relevant project overlay, current task/issue, and role-specific instructions.
3. [The agent network](docs/AGENT_NETWORK.md) for current worker identities, capabilities and ownership.

## Inheritance rules

- The core protocol is mandatory, not optional guidance. It applies to all existing and future agents, workers, workflows, skills, scripts and delegated tasks.
- Do not copy policy into separate prompts as a competing source of truth. Load or link the canonical protocol; changes must be made in the canonical document and reviewed through Git.
- Runtime workers must call `ultron.core_protocol.load_core_protocol()` before processing tasks. LLM adapters must inject that same file into the system prompt.
- New workflows that execute agent work must use the shared worker/runtime or explicitly load the canonical protocol and prove equivalent enforcement in tests.
- If the protocol is missing, unreadable, has an unsupported version, or conflicts with a higher-priority safety rule, fail closed and report BLOCKED. Never silently continue with stale instructions.
- Project overlays may add stricter rules; they cannot weaken or override the core protocol.

## Operating sequence

For every bounded task:

`INSPECT → IDENTIFY FLAWS → REPRODUCE → FIX → TEST → VERIFY → COMPLETE → NEXT`

For each revenue opportunity, preserve the ordered business lifecycle:

`ONE REVENUE OPPORTUNITY → COMPLETE → LAUNCH → GET PAID → STABILIZE → AUTOMATE → NEXT`

Advance automatically only when the current stage is independently verified and the next stage is eligible. Do not bypass approval gates.

## Tool and cost policy

- Choose the best tool actually available to the current agent, with verified access and permissions.
- Prefer existing free tiers and verified free LLM/API credits; use Composio integrations only when the relevant connected tool is present and authorised.
- Use CapCut for video editing only when available and authorised; other free tools may be selected when they are a better fit.
- Check current pricing, quotas, credit balance, data handling and terms before use. £0 upfront is the default. Never fall back to paid usage, buy credits, subscribe or incur a commitment without explicit approval.
- A model, integration, account or capability not exposed to the worker is not available merely because it appears in documentation. Do not invent tool access or claim an action occurred.

## Safety and evidence

- Preserve project scope, existing working operations and user-approved exclusions.
- Keep secrets and sensitive personal data out of source, prompts, logs, issues and public repositories.
- External publishing, messages, payments, spending, legal commitments, account/permission changes and production changes remain subject to the exact approval matrix in the core protocol.
- Use the protocol's task statuses and evidence-based definition of done. Never mark a draft, mock, scheduled job, test fixture or unverified integration as live or complete.
- Work on feature branches and pull requests. Do not commit directly to `main`.

If any local instruction conflicts with the canonical protocol, follow the stricter rule and escalate the conflict rather than silently choosing one.
