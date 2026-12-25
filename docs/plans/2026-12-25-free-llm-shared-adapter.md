# Free-LLM Shared Adapter Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a provider-neutral LLM adapter that preserves the existing OpenRouter zero-price path and optionally connects ULTRON to the Free-LLM Router without changing current worker or agent permissions.

**Architecture:** Keep `run_analysis` as the public specialist-analysis entry point. Move provider selection and OpenAI-compatible chat completion transport behind `ultron.llm_client`. The OpenRouter backend retains its live catalogue and zero-price check; the Free-LLM Router backend uses its local OpenAI-compatible endpoint, ready-model probe, router key and restricted `auto:*` profiles.

**Tech Stack:** Python 3.12, urllib, pytest, Ruff, GitHub Actions.

## Global Constraints

- `ULTRON_AI_ENABLED` remains false unless explicitly set to true.
- OpenRouter remains the backwards-compatible default.
- OpenRouter inference must verify prompt and completion prices are exactly zero before sending a prompt.
- Free-LLM Router is local-first; a GitHub-hosted runner cannot reach the owner's local loopback address.
- The Free-LLM Router may select only from its free catalogue; only no-card provider keys may be added to its local configuration under the owner's £0 policy.
- No paid fallback, credit purchase, subscription, card-required provider, external delivery, customer contact, publishing, spending, merge or production deployment is enabled by this change.
- Existing worker queue, four-agent allowlists, specialist profile permissions, prompt guards, skill allowlists, structured result validation and NOT_VERIFIED status must remain intact.
- No secrets are committed, logged, or sent in prompts.

---

### Task 1: Provider configuration contract

**Files:**
- Create: `ultron/llm_client.py`
- Test: `tests/test_llm_client.py`

**Interfaces:**
- Consumes: environment variables `ULTRON_LLM_PROVIDER`, `ULTRON_LLM_BASE_URL`, `ULTRON_LLM_MODEL`, `ULTRON_LLM_ALLOW_REMOTE_ROUTER`, `ULTRON_LLM_API_KEY`, `FREE_LLM_API_KEY`, `OPENROUTER_API_KEY`, and `ULTRON_OPENROUTER_FREE_MODELS`, plus `ULTRON_LLM_ALLOWED_PROVIDER_SLUGS` for router mode.
- Produces: immutable `LLMConfig` and `load_llm_config(environ=None) -> LLMConfig`.
- Errors: `ProviderConfigurationError` for missing credentials, unknown provider, invalid URL, non-allowlisted router model, or unapproved remote endpoint.

- [ ] **Step 1: Add the focused failing test**

The provider configuration tests are in `tests/test_llm_client.py`; they cover OpenRouter default compatibility, Free-LLM Router local defaults, router-key requirement, rejection of pinned non-auto models, rejection of remote plain HTTP, rejection of unknown providers, and mandatory no-card provider slug allowlisting.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_llm_client.py`

Observed red phase: GitHub Actions CI reached the new tests and failed on the missing no-card provider allowlist contract and router preflight checks (run #1082, commit `75d9289`). The initial earlier attempt stopped at lint before tests.

- [ ] **Step 3: Implement the minimum configuration behaviour**

Use a frozen dataclass. Preserve OpenRouter's existing API base and first allowlisted model. For Free-LLM Router, default to `http://127.0.0.1:4000/v1` and `auto:smart`; require a router key and a non-empty comma-separated allowlist of no-card provider slugs; permit only documented `auto`, `auto:fast`, `auto:smart`, `auto:coding`, `auto:long`, `auto:vision`, `auto:reasoning`, and `auto:spread` profiles. Permit loopback HTTP; require explicit opt-in and HTTPS for a remote router URL. Do not silently switch providers.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_llm_client.py`

Expected: all provider configuration tests pass.

- [ ] **Step 5: Run the affected integration check**

Run: `ruff check ultron/llm_client.py tests/test_llm_client.py`

Expected: no lint findings.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/llm_client.py tests/test_llm_client.py
git commit -m "feat: add shared LLM provider configuration"
```

### Task 2: Shared completion transport and OpenRouter compatibility

**Files:**
- Modify: `ultron/llm_client.py`
- Modify: `ultron/ai_adapter.py`
- Modify: `tests/test_ai_adapter.py`
- Test: `tests/test_llm_client.py`

**Interfaces:**
- Consumes: `LLMConfig`, chat messages, and the existing injectable `_request_json` transport.
- Produces: `request_completion_json(config, messages, request_json, select_free_model) -> tuple[dict, str, dict]`.
- Existing public interface remains: `run_analysis(agent, profile_id, prompt, skill_id=None) -> dict`.

- [ ] **Step 1: Add focused tests**

Verify the Free-LLM Router probes `GET /v1/models?ready=1` before inference, uses the configured `auto:smart` model, posts to `/v1/chat/completions`, parses structured JSON, and never calls the OpenRouter catalogue. Verify an empty ready-model catalogue blocks inference. Preserve the existing OpenRouter test proving zero pricing is checked before inference and no `response_format` is sent.

- [ ] **Step 2: Verify the relevant failure**

Run: `pytest -q tests/test_llm_client.py tests/test_ai_adapter.py`

Expected: new router transport tests fail because the shared completion transport is not implemented.

- [ ] **Step 3: Implement the minimum shared transport**

Keep the HTTP transport injectable and bounded by the existing response-size and timeout limits. For OpenRouter, fetch `/models`, call `select_free_model`, then post to `/chat/completions`. For Free-LLM Router, fetch `/models?ready=1&all=1`, require at least one ready provider/model pair, verify every provider slug is in the configured no-card allowlist, then post to `/chat/completions` using only the allowlisted auto profile. Parse JSON locally; never request provider-specific JSON mode. Return the actual model name when the router supplies it, otherwise the requested profile. Preserve provider usage metadata.

- [ ] **Step 4: Verify the focused pass**

Run: `pytest -q tests/test_llm_client.py tests/test_ai_adapter.py`

Expected: all adapter tests pass, including the existing OpenRouter zero-price checks.

- [ ] **Step 5: Run the affected integration check**

Run: `pytest -q tests/test_worker.py`

Expected: existing dry-run, queue, agent allowlist, evidence and NOT_VERIFIED tests remain green.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add ultron/llm_client.py ultron/ai_adapter.py tests/test_llm_client.py tests/test_ai_adapter.py
git commit -m "feat: route specialist analysis through shared LLM adapter"
```

### Task 3: Runtime documentation and CI acceptance

**Files:**
- Modify: `docs/FREE_LLM_SHARED_RUNTIME.md`
- Modify: `docs/RUNTIME_PROVIDER_AND_DEPLOYMENT.md`
- Modify: `docs/MASTER_CONTROL_DASHBOARD.md`
- Modify: `.github/workflows/agent-runtime.yml`

**Interfaces:**
- Consumes: the provider configuration contract and runtime tests from Tasks 1–2.
- Produces: explicit setup, deployment and status instructions for local/private router use and the existing GitHub-hosted OpenRouter path.

- [ ] **Step 1: Update documentation**

Document the exact environment variables, no-card provider allowlist, router key handling, local/private networking requirement, default-off state, and separate owner-controlled provider credential setup. Pass the provider selector, endpoint, profile, allowlist and router key from GitHub Actions variables/secrets to both worker paths without changing the runner type or enabling the provider. Update the dashboard to show the adapter as implemented only after CI passes; runtime remains NOT VERIFIED until configured and smoke-tested.

- [ ] **Step 2: Verify repository policy**

Run: `python scripts/validate_repository.py`

Expected: repository policy validation passes with the updated runtime status.

- [ ] **Step 3: Run full CI**

Run: `ruff check . && pytest -q && python -m ultron.worker --controls-dry-run && python scripts/validate_repository.py`

Expected: all commands exit zero.

- [ ] **Step 4: Commit the passing deliverable**

```bash
git add docs/FREE_LLM_SHARED_RUNTIME.md docs/RUNTIME_PROVIDER_AND_DEPLOYMENT.md docs/MASTER_CONTROL_DASHBOARD.md
git commit -m "docs: document shared free LLM runtime controls"
```

## Unresolved operational decision

A real Free-LLM Router endpoint is not available to GitHub-hosted runners at the owner's `localhost`. The first live deployment target must therefore be either (a) a local/private ULTRON runner colocated with the router, or (b) a separately secured HTTPS router host. No hosting provider or paid service is assumed. Until that decision and owner-side router setup exist, only mocked CI tests can run and AI remains disabled.
