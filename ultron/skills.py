"""Provider-separated skill discovery and configuration helpers.

This module validates names and builds configuration; it does not install or
execute third-party skills. Skill content must be reviewed before enabling it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True, slots=True)
class SkillDefinition:
    name: str
    provider: Literal["claude", "codex", "generic"]
    source: str
    install_hint: str = ""
    enabled: bool = False


@dataclass(frozen=True, slots=True)
class ClaudeSkillConfig:
    cwd: str
    setting_sources: tuple[str, ...]
    skills: tuple[str, ...] | Literal["all"]


@dataclass(frozen=True, slots=True)
class CodexInstallCommand:
    command: str
    source: str


def load_skill_registry(path: str | Path) -> list[SkillDefinition]:
    """Load a JSON skill catalogue without implicitly enabling its entries."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise TypeError("skill registry must be a JSON list")
    definitions: list[SkillDefinition] = []
    names: set[tuple[str, str]] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError("each skill registry entry must be an object")
        name = item.get("name")
        provider = item.get("provider")
        source = item.get("source")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("skill name must be a non-empty exact name")
        if provider not in {"claude", "codex", "generic"}:
            raise ValueError(f"unsupported skill provider: {provider}")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("skill source must be a non-empty string")
        if any(char.isspace() for char in name) or name.endswith(":*") or "*" in name:
            raise ValueError("wildcard or whitespace skill names are not allowed")
        key = (provider, name)
        if key in names:
            raise ValueError(f"duplicate skill: {provider}:{name}")
        names.add(key)
        enabled = item.get("enabled", False)
        if type(enabled) is not bool:
            raise ValueError("skill enabled must be a boolean")
        definitions.append(
            SkillDefinition(
                name=name,
                provider=provider,
                source=source.strip(),
                install_hint=str(item.get("install_hint", "")),
                enabled=enabled,
            )
        )
    return definitions


def validate_skill_selection(
    available_names: list[str],
    selection: list[str] | Literal["all"],
) -> list[str]:
    """Validate exact skill names; wildcard suffixes and implicit matches fail."""
    if selection == "all":
        return list(dict.fromkeys(available_names))
    if not isinstance(selection, list):
        raise TypeError("skill selection must 'all' or a list of exact skill names")
    if any(not isinstance(name, str) or not name or any(c.isspace() for c in name) for name in selection):
        raise ValueError("skills must be exact non-empty names")
    if any("*" in name for name in selection):
        raise ValueError("wildcards are not allowed; use exact skill names")
    if len(set(selection)) != len(selection):
        raise ValueError("duplicate skill selection")
    available = set(available_names)
    missing = [name for name in selection if name not in available]
    if missing:
        raise ValueError(f"unknown skill: {', '.join(missing)}")
    return list(selection)


def build_claude_config(
    cwd: str | Path,
    discovered_names: list[str],
    selection: list[str] | Literal["all"] = "all",
) -> ClaudeSkillConfig:
    """Build Claude Agent SDK settings without requiring the SDK to be installed."""
    chosen = validate_skill_selection(discovered_names, selection)
    if selection == "all":
        skills: tuple[str, ...] | Literal["all"] = "all"
    else:
        skills = tuple(chosen)
    return ClaudeSkillConfig(
        cwd=str(Path(cwd)),
        setting_sources=("user", "project"),
        skills=skills,
    )


def codex_install_command(skill_name: str, source: str) -> CodexInstallCommand:
    """Return a reviewable Codex installer command; never execute it here."""
    if not skill_name or any(char.isspace() for char in skill_name) or "*" in skill_name:
        raise ValueError("Codex skill must be identified by an exact name or source URL")
    if not source.startswith(("https://", "gh-")):
        raise ValueError("Codex skill source must be a trusted URL or installer slug")
    if source.startswith("https://"):
        command = f"$skill-installer install {source}"
    else:
        command = f"$skill-installer {source}"
    return CodexInstallCommand(command=command, source=source)


def discover_project_skills(root: str | Path, provider: Literal["claude", "codex"]) -> list[str]:
    """Discover project-local skills using the provider's supported directory."""
    if provider not in {"claude", "codex"}:
        raise ValueError("provider must be claude or codex")
    folder = ".claude/skills" if provider == "claude" else ".agents/skills"
    base = Path(root) / folder
    names: list[str] = []
    if not base.exists():
        return names
    for skill_file in sorted(base.glob("*/SKILL.md")):
        content = skill_file.read_text(encoding="utf-8")
        name = next(
            (line.partition(":")[2].strip() for line in content.splitlines() if line.startswith("name:")),
            "",
        )
        if not name or any(char.isspace() for char in name):
            raise ValueError(f"skill has no valid exact name: {skill_file}")
        if any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in name):
            raise ValueError(f"skill has no valid exact name: {skill_file}")
        if name != skill_file.parent.name:
            raise ValueError(f"skill name must match its directory: {skill_file}")
        if name.endswith(":*") or "*" in name:
            raise ValueError(f"wildcard skill name is not allowed: {name}")
        names.append(name)
    return names
