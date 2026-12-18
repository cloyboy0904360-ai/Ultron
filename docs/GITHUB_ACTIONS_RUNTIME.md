# ULTRON Six-Specialist GitHub Actions Runtime

## Deployment model

ULTRON schedules six specialist workers: NOVA, FORGE, SALES, OPS, FINANCE and PIXEL. Each is a bounded one-shot worker that acquires at most one task and exits. The workflow is scheduled every fifteen minutes and may also run on an authorised issue-label event. It is not a continuously resident service.

## Queue identities

| Specialist | Label | Core permission boundary |
| --- | --- | --- |
| NOVA | `agent:nova` | REVENUE |
| FORGE | `agent:forge` | OPERATIONS |
| SALES | `agent:sales` | REVENUE |
| OPS | `agent:ops` | COMMERCE |
| FINANCE | `agent:finance` | FINANCE_CONTROL |
| PIXEL | `agent:pixel` | COMMERCE |

A GitHub issue must be authored by a repository owner, collaborator or member, carry exactly one specialist label and carry `status:ready`. Its body contains exactly one fenced `ultron-task` JSON object with `operation` and `input`.

Legacy labels remain mapped to their previous core permission boundary for compatibility, but new tasks should use the six canonical labels.

## Execution evidence

Each task run records:

- specialist ID, task issue number and unique run ID;
- attempt number and lease;
- structured operation result or privacy-screened failure;
- lifecycle events `TASK_STARTED`, `TASK_COMPLETED`, `TASK_BLOCKED` or `TASK_FAILED`.

GitHub issue comments remain the source-of-truth evidence. When `ULTRON_TASK_EVENTS_WEBHOOK_URL` is configured, the worker additionally sends each event to Make. Make delivery failure does not erase the GitHub evidence.

## AI and safety

- AI is disabled by default.
- Inference requires a fresh `OPENROUTER_API_KEY` secret, `ULTRON_AI_ENABLED=true` and an explicit `ULTRON_OPENROUTER_FREE_MODELS` allowlist.
- The selected model must be present in the live catalogue and have exactly zero prompt and completion prices.
- There is no paid fallback.
- Specialist operation allowlists are narrower than the shared core boundary.
- No spending, payment, refund, supplier purchase, customer message, listing publication, dispatch, merge or deployment is permitted by these workers.

## Acceptance gates

1. `ruff check .`
2. `pytest -q`
3. `python scripts/validate_repository.py`
4. One synthetic smoke task through each specialist, with output and event records inspected.
5. Make stores start and terminal events in an append-only task-event store.
6. Free AI provider selection and inference are verified with no paid usage.

The Make staging scenario is currently inactive because the event payload has not yet been sampled and the team's data-store allowance has no available capacity. The existing heartbeat scenario remains separate and unchanged.
