# Isolated LLM CLI development environment

This optional environment installs the `llm` command-line package without adding it to ULTRON's production dependencies or enabling any model provider.

## Create the environment

From the repository root, with Python 3.12 available:

```bash
python3.12 -m venv .venv-llm
. .venv-llm/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-llm-dev.txt
```

On Windows PowerShell, activate with:

```powershell
.\\.venv-llm\\Scripts\\Activate.ps1
```

Then install the same requirements file:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-llm-dev.txt
```

## Verify installation without a provider

```bash
llm --version
llm plugins
```

These commands verify the CLI installation and list installed plugins. They do not make an inference request and do not require an API key.

## Safety boundary

- `llm` is an optional developer tool, not an LLM model and not ULTRON's shared inference adapter.
- It is intentionally kept out of `pyproject.toml` production dependencies and the standard `requirements-dev.txt` file.
- Do not configure an API key, install a provider plugin, or run a prompt as part of this installation check.
- Provider selection, API credentials, live inference and any AI runtime activation remain separate approval gates.
- Free model availability and pricing must be checked against the provider's live catalogue before any later inference test.

## Remove the environment

Deactivate it, then delete the `.venv-llm` directory. It is local and is not committed to Git.
