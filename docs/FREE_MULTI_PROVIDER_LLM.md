# Free Multi-Provider LLM Integration

**Status: IMPLEMENTED ON FEATURE BRANCH — NOT ENABLED OR VERIFIED LIVE.**

ULTRON now has an optional OpenAI-compatible provider adapter alongside its existing OpenRouter adapter. The implementation is based on the provider directory at https://github.com/open-free-llm-api/awesome-freellm-apis and its published endpoint examples.

## Supported provider candidates

| Provider key | Fixed API base URL | GitHub Actions secret |
|---|---|---|
| `groq` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` |
| `nvidia_nim` | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` |
| `ovhcloud` | `https://oai.endpoints.kepler.ai.cloud.ovh.net/v1` | `OVHCLOUD_AI_API_KEY` |
| `chutes` | `https://llm.chutes.ai/v1` | `CHUTES_API_KEY` |
| `llm7` | `https://api.llm7.io/v1` | `LLM7_API_KEY` |

These are supported integration candidates, not a guarantee that a particular model or account currently has free access. Provider terms, model availability and quotas can change. The directory is a discovery source, not a billing authority.

## Fail-closed activation

AI remains disabled unless the repository variable `ULTRON_AI_ENABLED` is explicitly set to `true`. To select one compatible provider, configure these GitHub Actions repository variables:

- `ULTRON_AI_ENABLED=true`
- `ULTRON_LLM_PROVIDER=groq` (or another exact provider key from the table)
- `ULTRON_LLM_MODEL=<exact model ID enabled on that provider account>`
- `ULTRON_LLM_ZERO_COST_CONFIRMED_GROQ=true` (or the matching provider-specific variable, e.g. `ULTRON_LLM_ZERO_COST_CONFIRMED_NVIDIA_NIM=true`) only after independently checking the provider's current account terms, model price, quota and overage behaviour.

Add only the selected provider's API key as a GitHub Actions repository secret. The workflow conditionally exposes only the selected provider's secret to the worker job; no key belongs in source, issue text, logs or task input.

The provider-specific zero-cost variable is an explicit owner attestation, not an automated price check. Do not set it if any charge, paid credit, card requirement, automatic top-up or uncertain overage can occur. If free access cannot be verified, leave the provider disabled.

## Behaviour and safety

- Existing OpenRouter behaviour is retained when `ULTRON_LLM_PROVIDER` is blank.
- Selecting a provider routes the existing `ai_analysis` task through its fixed, allowlisted endpoint. Arbitrary endpoints are not accepted.
- The selected model ID is explicit; the adapter does not guess or silently change models.
- There is no paid fallback, automatic provider rotation, account registration or purchase.
- Requests have bounded prompt/response sizes and a timeout. Provider errors fail the task; credentials and provider response bodies are not copied into error messages.
- The adapter only returns structured analysis. It cannot call tools, publish, send messages, spend, accept terms or execute external actions.
- Results remain `NOT_VERIFIED`; a model response is not independent evidence.
- The provider directory's rate limits are informational and may change. Respect the live limit shown in the provider console.

## Installation and verification

The feature branch adds:
- `ultron/provider_registry.py` — fixed provider and credential allowlist.
- `ultron/multi_provider_adapter.py` — bounded chat-completion adapter.
- `tests/test_provider_registry.py` and `tests/test_multi_provider_adapter.py` — configuration and fail-closed tests.
- Workflow environment wiring using GitHub Actions variables and secrets.

No provider key has been created or installed, no provider account has been connected, no model request has been sent, and no spend has occurred. Live provider verification remains BLOCKED until the owner configures and verifies one provider. CI and security workflow results are required before this branch can be considered verified.
