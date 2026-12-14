# ULTRON Operating System Delivery Status

**Branch:** `feature/ultron-16-agent-operating-system`  
**Pull request:** [#87 — Build ULTRON sixteen-agent operating system foundation](https://github.com/cloyboy0904360-ai/Ultron/pull/87)  
**Current release state:** NOT VERIFIED — draft PR; CI fixes and live runtime acceptance remain.

## Implemented in this branch

- CI evidence: GitHub Actions run `49275757657` completed successfully on the tested branch commit; `ruff check .`, `pytest -q`, and `python scripts/validate_repository.py` all passed.

- Sixteen independent agent identities with individual operation allowlists, one named skill each and a read-only tool scope.
- Thirty-two original agent-specific skill files: one Claude skill and one Codex project skill per agent; a shared original `create-plan` skill for both runtimes; and the upstream Apache-2.0 `gh-address-comments` Codex skill with its helper script and licence.
- Claude Agent SDK adapter using the supplied project/user settings and exact-name skill loading.
- Codex project skill discovery and safe installer-command generation; no installer is run automatically.
- SQLite task queue with idempotency keys, atomic task claims, leases, bounded retries, legal lifecycle transitions and event history.
- Public local task submission/execution entrypoint with task evidence.
- Local and GitHub Issues-backed agent handoff functions with source/target permission checks, idempotency, trace and cycle protection.
- Per-agent heartbeat records and append-only run evidence for the local runtime.
- Sixteen-worker GitHub Actions matrix, agent-specific issue routing and a read-only watchdog workflow.
- Updated operating and runtime documentation.

## Important operating limits

- The existing business handlers remain deterministic Python functions. This branch does not turn them into sixteen independent reasoning models.
- Claude SDK model execution is optional. The SDK, model access and authentication are not installed or verified by this branch.
- Codex skills are committed in the repository; actual loading by a Codex runtime must be verified in that environment.
- GitHub Actions runs on a schedule and events; it is not a persistent 24/7 process.
- The local SQLite queue and the GitHub Issues remote queue are separate adapters. The scheduled GitHub worker uses GitHub Issues; local SQLite state is not automatically shared between ephemeral GitHub runners.
- A GitHub Actions heartbeat summary is produced per worker run. Make delivery is optional and is only verified when the webhook secret is configured and a live delivery succeeds.
- No production merge, deployment, commerce action, customer message, payment, purchase or external publication has been performed.

## Remaining acceptance gates

1. Pass `ruff check .`, `pytest -q`, and `python scripts/validate_repository.py` on the feature branch.
2. Verify all sixteen identities can be dispatched by the GitHub Actions matrix and each job records a truthful heartbeat.
3. Verify the watchdog can see fresh, failed, stale and missing worker runs.
4. Run controlled task tests for each identity, including an operation-denial case.
5. Verify a GitHub-backed handoff creates one child issue, the target agent receives it, duplicate handoff requests do not duplicate it, and cycles are rejected.
6. Verify stale lease recovery and bounded attempts against real GitHub Issues.
7. If enabled, verify the Make webhook delivery in the connected account.
8. If enabled, install/configure the Claude Agent SDK in the intended environment and verify one read-only model task using the correct skill.
9. Confirm the user-facing operator process for starting, monitoring, pausing and recovering tasks.

**Completion rule:** do not mark ULTRON 100% complete until all applicable acceptance gates have evidence. The feature branch and draft pull request are not production activation. The experimental upstream `create-plan` path from the deprecated `openai/skills` repository was not retrievable, so ULTRON includes an original project-local `create-plan` skill instead.
