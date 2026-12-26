# Independent Agent Runtime Foundation

**Release:** PR #151 — foundation only.
**Canonical registry:** `config/agents/department_registry.json`.

## What this change provides

- Fourteen unique department IDs can be resolved independently.
- Each contract exposes its mandate, runtime owner, existing specialist profile,
  capabilities, permissions, prohibited actions and acceptance evidence.
- A typed task envelope validates objectives, input shape and evidence criteria.
- Secret-like fields are rejected recursively.
- Tasks involving external actions are held as `AWAITING_APPROVAL`.

## What this change does not provide

- No LLM inference or model connection.
- No independent background processes or agent loops.
- No tool execution, external communication or publishing.
- No production deployment.

The fourteen departments still share the four existing deterministic runtime
workers. This PR creates a safe, independently addressable contract layer; it
does not claim that fourteen autonomous AI agents are live.

## Acceptance criteria

1. All fourteen departments load with unique IDs.
2. Each department resolves to a bounded contract.
3. Invalid departments, objectives and input structures are rejected.
4. Secret-like input fields are rejected at any nesting depth.
5. External-action tasks are held for human approval.
6. Existing CI, security and repository policy checks pass.

## Next steps

After this foundation is merged and verified, implement the model adapter
separately. Keep model inference disabled by default until a genuinely free
local runtime is tested on available hardware. Then add the orchestrator,
least-privilege tool adapters, independent audit and recovery tests.
