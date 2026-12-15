# OpenRouter setup for ULTRON

## Current state

AI is disabled by default. The GitHub Actions workflow reads the repository variable `ULTRON_AI_ENABLED`; if it is absent or empty, the workflow passes `false`. The adapter supports one bounded analysis request at a time and never enables model tools or external actions.

## Required private configuration

1. Revoke the API key previously exposed in a chat.
2. Create a replacement key privately in OpenRouter.
3. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Set the name to `OPENROUTER_API_KEY` and paste the replacement value directly into GitHub. Never paste it into a chat, issue, source file or workflow log.
5. Recommended initial candidate: `google/gemma-4-26b-a4b-it:free`. OpenRouter currently lists this exact free variant at zero input/output price and documents support for `response_format` JSON output. Recheck the live `/models` catalogue immediately before activation; catalogue availability and pricing can change.
6. Set `ULTRON_OPENROUTER_FREE_MODELS` to that exact model ID only after the live catalogue confirms both `prompt` and `completion` prices are exactly zero. The adapter independently repeats this check before every inference request and rejects an empty allowlist, a non-`:free` ID, a missing catalogue entry, missing pricing or any non-zero price.
7. Keep the repository variable `ULTRON_AI_ENABLED` unset or set to `false` until the owner separately approves activation and the test suite passes. Only after that approval should it be set to `true`.

## Safeguards

- The catalogue is checked before every inference request.
- Only the first explicitly allowlisted model is considered; no alternate or paid fallback is attempted.
- Each invocation performs one inference request, with a 700-token output cap and a bounded response size.
- The adapter rejects obvious credential patterns and common email/UK-mobile contact patterns in prompts. This is not a complete personal-data detector; task authors must still remove personal identifiers, payment details and private customer data before submitting a prompt.
- The adapter has no tool-calling interface.
- AI results are marked `NOT_VERIFIED`; they cannot establish verified task completion.
- No daily allowance is claimed or enforced by this adapter. Provider limits can change; stop on any provider error or rate limit.
- AI remains unavailable when the feature flag, secret or free-model allowlist is missing.

## Activation boundary

Do not enable the feature or make a live provider request as part of code testing. Enabling AI, adding the replacement secret, selecting production model configuration and running the first live request require separate owner action and approval.
