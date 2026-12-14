"""Optional Claude Agent SDK adapter; no SDK or model spend is required by core ULTRON."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ultron.agent_registry import get_agent
from ultron.skills import discover_project_skills, validate_skill_selection


def create_claude_options(
    agent_id: str,
    cwd: str | Path,
    discovered_skill_names: list[str] | None = None,
) -> Any:
    """Create Claude SDK options using project-local exact skill names."""
    agent = get_agent(agent_id)
    discovered = discovered_skill_names
    if discovered is None:
        discovered = discover_project_skills(cwd, "claude")
    selection = validate_skill_selection(discovered, list(agent.skills))
    try:
        from claude_agent_sdk import ClaudeAgentOptions
    except ImportError as exc:
        raise RuntimeError(
            "Claude Agent SDK is not installed; core ULTRON remains available without it"
        ) from exc
    return ClaudeAgentOptions(
        cwd=str(Path(cwd)),
        setting_sources=["user", "project"],
        skills=selection,
        allowed_tools=list(agent.allowed_tools),
    )


async def run_claude_agent(
    agent_id: str,
    prompt: str,
    cwd: str | Path,
    discovered_skill_names: list[str] | None = None,
) -> list[Any]:
    """Run one explicitly requested Claude SDK turn and return its messages."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    try:
        from claude_agent_sdk import query
    except ImportError as exc:
        raise RuntimeError(
            "Claude Agent SDK is not installed; configure it separately to enable model reasoning"
        ) from exc
    options = create_claude_options(agent_id, cwd, discovered_skill_names)
    messages = []
    async for message in query(prompt=prompt, options=options):
        messages.append(message)
    return messages
