# ULTRON

Secure, testable foundation for the ULTRON operating system.

## Current scope

- Harden repository governance, security controls, and CI validation.
- Build a guarded payment-to-delivery pathway with automated tests. Live payment-provider verification, webhook processing, and fulfilment integrations must be independently configured and verified before production use.
- Maintain development, staging, and production separation with safe deployment procedures.

## Quick start

Use Python 3.12. In GitHub Codespaces, the repository's `.devcontainer/devcontainer.json` installs the project dependencies automatically when the Codespace is created.

For a local environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -q
ruff check .
python scripts/validate_repository.py
```

On Windows PowerShell, activate the environment with `.venv\\Scripts\\Activate.ps1`.

## AI provider configuration

The current optional analysis adapter uses OpenRouter, not the OpenAI API. It is disabled by default and requires private repository configuration documented in `docs/OPENROUTER_SETUP.md`. Do not commit API keys or paste them into chat. Keep AI disabled unless the owner separately approves activation and verifies the selected model is zero-priced.

## Repository structure

- `ultron/` core Python modules for the current pathway implementation
- `tests/` automated tests
- `docs/` architecture, audit, execution status, and deployment procedures
- `.github/workflows/` CI, security scanning, and deployment controls
- `config/environments/` environment-specific non-secret configuration

## Operations control documents

- `docs/MASTER_CONTROL_DASHBOARD.md`
- `docs/ASSET_AUDIT.md`
- `docs/TASK_REGISTER.md`
- `docs/AGENT_NETWORK.md`
- `docs/CORE_RELEASE_GATE.md`
- `docs/GITHUB_ACTIONS_RUNTIME.md`
- `docs/COMMAND_SYSTEM.md`
