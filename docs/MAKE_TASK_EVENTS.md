# ULTRON specialist task-event bridge

## Current staging state

- Make staging scenario: **ULTRON — Specialist Task Events (Staging)** (scenario ID `9203342`).
- Trigger: generic Make custom webhook.
- Scenario state: inactive; it contains only the trigger.
- The existing `ULTRON — Central Agent Heartbeat` scenario and heartbeat data store are unchanged.
- A separate task-event data store could not be created because the Make team's data-store allowance reported no available storage.
- No task-event webhook URL is stored in GitHub or exposed in repository files.

## Event contract

The worker creates one JSON event per lifecycle transition:

- `TASK_STARTED`
- `TASK_COMPLETED`
- `TASK_BLOCKED`
- `TASK_FAILED`

Fields: `schema_version`, `event_id`, `event_type`, `agent_id`, `task_id`, `run_id`, `attempt`, `timestamp`, `status`, `result_summary`, `evidence_ref`, `error_type`, and `external_actions_performed`.

GitHub issue comments remain the durable fallback. Make delivery is attempted only when `ULTRON_TASK_EVENTS_WEBHOOK_URL` is configured. Delivery errors are recorded without deleting GitHub evidence.

## Activation prerequisites

1. Make storage capacity must be made available without purchasing an upgrade; otherwise use an already-approved free persistence destination.
2. The webhook must receive a synthetic event so Make can expose the real payload fields.
3. Add the webhook URL to GitHub Actions as secret `ULTRON_TASK_EVENTS_WEBHOOK_URL`; do not paste it into source, issue bodies or logs.
4. Add the Make Data Store Add/Replace Record step with a unique `event_id` key and verify that each lifecycle event is stored.
5. Activate only after the event sample and stored record are verified.

The Make scenario is intentionally inactive until these prerequisites are satisfied.
