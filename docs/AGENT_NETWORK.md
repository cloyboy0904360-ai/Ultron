# ULTRON Six-Specialist Agent Network

ULTRON now defines six specialist identities, each with a distinct task label, mission, operation allowlist and execution identity. They are scheduled as six independent one-shot GitHub Actions jobs. They share four existing permission-boundary groups; this does not make them six always-on processes.

## Specialist identities

| Specialist | Queue label | Permission boundary | Responsibility |
| --- | --- | --- | --- |
| NOVA | `agent:nova` | REVENUE | Discover and evidence-check zero-upfront income opportunities. |
| FORGE | `agent:forge` | OPERATIONS | Build and test technical systems. |
| SALES | `agent:sales` | REVENUE | Qualify customers, leads and revenue routes; draft outreach. |
| OPS | `agent:ops` | COMMERCE | Check fulfilment readiness and coordinate operational tasks. |
| FINANCE | `agent:finance` | FINANCE_CONTROL | Verify costs, fees, payouts and net returns. |
| PIXEL | `agent:pixel` | COMMERCE | Prepare original, rights-aware content and audience assets. |

## Queue and execution

- Queue source: GitHub Issues.
- A task must carry exactly one specialist label and one lifecycle label.
- Each specialist polls only its own exact label; it cannot consume another specialist's task.
- Scheduled jobs run as six separate one-shot jobs every fifteen minutes, with a maximum of four jobs running concurrently.
- Issue-triggered jobs use a specialist-specific concurrency group.
- Each run records specialist ID, issue number, run ID, attempt, lease and structured result evidence.
- Lifecycle event types are `TASK_STARTED`, `TASK_COMPLETED`, `TASK_BLOCKED` and `TASK_FAILED`.
- GitHub issue comments remain the durable evidence record. Make delivery is an additional event sink.

## Permission boundaries

| Boundary | Specialist roles | Limits |
| --- | --- | --- |
| REVENUE | NOVA, SALES | Research and drafts only; no messages sent or campaigns launched. |
| OPERATIONS | FORGE | Technical checks and review preparation; no merges or deployments. |
| COMMERCE | OPS, PIXEL | Readiness checks and draft assets; no listing publication, supplier orders or dispatch. |
| FINANCE_CONTROL | FINANCE | Read-only calculations and controls; no spending, transfers or refunds. |

Specialist operation allowlists are narrower than their shared core boundary. A role cannot use delegation to bypass its own allowlist.

## AI reasoning

AI remains opt-in and disabled unless the provider secret and explicit free-model allowlist are configured. The adapter must verify that both prompt and completion prices are zero for the selected model. There is no paid-model fallback. AI output remains `NOT_VERIFIED` until its claims are independently checked.

## Current verification boundary

- Six specialist definitions and queue-routing code are present on the feature branch.
- Synthetic smoke tests have been added; they are not yet verified until CI passes.
- Make staging webhook scenario exists but is inactive. Data-store creation was blocked by exhausted Make storage allowance.
- No live AI inference is enabled.
- This feature branch is not merged or deployed.
