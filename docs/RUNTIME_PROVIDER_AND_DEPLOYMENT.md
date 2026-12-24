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
