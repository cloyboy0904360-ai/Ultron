# ULTRON runtime target and free AI provider

## Runtime target

The production execution target for ULTRON's current bounded worker architecture is **GitHub Actions on GitHub-hosted Ubuntu runners** in this public repository. The existing `.github/workflows/agent-runtime.yml` runs four short-lived role-scoped workers on a 15-minute schedule and can dispatch one labelled issue task. Each worker exits after its bounded task.

This is a real hosted execution target for scheduled and event-driven jobs. It is **not** a continuously resident process, web server, or 24/7 agent. Do not describe it as an always-on service. If the architecture later requires a persistent API/server or continuous queue consumer, that requires a separately selected and verified host; do not introduce a paid service or payment card under the zero-upfront-cost policy.

The repository is public. GitHub documents standard hosted runner usage as free for public repositories. Usage and platform limits still apply; scheduled runs can be delayed. Keep tasks bounded and idempotent.

## OpenRouter model

Default free model ID:

`nvidia/nemotron-3.5-lightning:free`

The runtime supplies this ID as the default `ULTRON_OPENROUTER_FREE_MODELS` value. An explicitly configured repository variable may override it. Before every inference, `ultron.model_policy.select_free_model` checks the live OpenRouter catalogue and rejects the model unless both prompt and completion prices are exactly zero. If the model is absent, unavailable, or no longer zero-priced, the request fails closed.

The free endpoint currently advertises 20 requests/minute and 50 requests/day. Failed requests can count toward the daily cap. Do not buy credits to raise limits. The free model endpoint does not support `response_format`; the adapter requests ordinary text and validates the returned JSON against its own strict schema. Do not send confidential information, secrets, or personal data to this free endpoint.

## Required GitHub configuration

1. Add repository Actions secret `OPENROUTER_API_KEY` using a key created in OpenRouter. Never paste the key into an issue, commit, or chat.
2. Optional repository Actions variable `ULTRON_OPENROUTER_FREE_MODELS`: leave unset to use the free model ID above, or set it to another verified `:free` model ID.
3. Keep repository variable `ULTRON_AI_ENABLED` set to `false` until the key is present and the provider test passes. AI is independently gated and is not enabled by this change.
4. Keep repository variable `ULTRON_HEARTBEAT_ENABLED` unset or `false`. The workflow explicitly passes a default-false value to the worker. External delivery remains off even if the webhook URL secret exists.
5. The heartbeat URL secret is only read by the worker after the explicit enablement variable is set to `true`. Do not set that variable as part of provider or runtime setup.

## Verification and release boundary

- CI must pass after this change.
- The provider smoke test must verify the live catalogue lists the configured model with zero prompt and completion pricing before one bounded inference is attempted.
- The result remains `NOT_VERIFIED` until separately checked by a human.
- No customer messages, posts, purchases, payments, or external webhook deliveries are enabled by this configuration.
- A real production deployment remains subject to the repository's separate release gate. The GitHub Actions worker target does not make the placeholder external-host deployment workflow a production server deployment.


## Shared ULTRON LLM adapter

The specialist analysis entry point uses `ultron.llm_client`. Provider selection is explicit and never silently falls back between ULTRON backends.

### Existing OpenRouter path (backwards-compatible default)

- `ULTRON_LLM_PROVIDER` defaults to `openrouter`.
- Keep `OPENROUTER_API_KEY` in Actions secrets and `ULTRON_OPENROUTER_FREE_MODELS` in a repository variable.
- Before every inference, ULTRON reads the OpenRouter catalogue and checks that both prompt and completion prices are exactly zero.
- The request omits unsupported `response_format` and validates JSON locally.
- If the model is missing, not free, unavailable or the request fails, ULTRON does not switch to a paid provider.

### Free-LLM Router path (local/private runtime only)

- Set `ULTRON_LLM_PROVIDER=free-llm-router`.
- Install and run the upstream router on the same private machine/network as the ULTRON worker. Its default OpenAI-compatible endpoint is `http://127.0.0.1:4000/v1`.
- Store the router's local API key as `FREE_LLM_API_KEY` or `ULTRON_LLM_API_KEY` in the worker's secret store. This is the router's own access key, not a paid provider key. Provider API keys are optional for guest mode when the router has a no-account provider ready. Never put the router key in a GitHub issue, prompt, repository file or log.
- Optional `ULTRON_LLM_BASE_URL` overrides the endpoint. Loopback HTTP is allowed; remote endpoints require HTTPS and `ULTRON_LLM_ALLOW_REMOTE_ROUTER=true`.
- `ULTRON_LLM_MODEL` defaults to `auto:smart`. ULTRON only accepts the documented `auto` profiles, not arbitrary pinned model IDs.
- Set `ULTRON_LLM_ALLOWED_PROVIDER_SLUGS` to a comma-separated allowlist of provider slugs whose current Free-LLM entries explicitly say no payment card is required. ULTRON calls `/v1/models?ready=1&all=1` and blocks the request if any ready provider is outside that allowlist or the router omits provider identity. This prevents auto-routing through card-required providers that may also appear in the broader Free-LLM catalogue.
- Add only providers whose current Free-LLM listing explicitly says no payment card is required. Do not add card-required providers, paid credits, trial-credit routes or paid fallback keys. Each provider's terms still apply.
- The router selects from its current free-model catalogue and handles provider-level quota failover internally. If all eligible free routes are unavailable, the task fails closed; ULTRON does not route to a paid service.

### Runner boundary

The current `.github/workflows/agent-runtime.yml` uses GitHub-hosted `ubuntu-latest` runners. Those runners cannot reach a router listening on the owner's device at `127.0.0.1`. Do not set `ULTRON_LLM_PROVIDER=free-llm-router` for the hosted workflow until a private runner colocated with the router or a separately secured HTTPS router endpoint is configured and tested. No self-hosted runner, public tunnel or remote host is created by this change.

### Release state

`ULTRON_AI_ENABLED` remains false by default. A successful mocked test proves adapter behaviour only; it does not prove a real router is installed, reachable, configured with no-card provider keys, or operational. Production AI use remains NOT VERIFIED until an owner-configured non-production smoke test confirms provider/model, quota behaviour and redacted logs.
