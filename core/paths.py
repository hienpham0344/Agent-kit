"""Kit layout resolution and active skill discovery."""

import os
import stat
from pathlib import Path

MIN_VERIFIED_SKILL_LINES = 45
NATIVE_SKILLS_JSON = ".agents/skills.json"


def _config(kit_dir: Path, relative: str, legacy: str = "") -> Path:
    preferred = kit_dir / "configs" / relative
    return preferred if preferred.exists() else kit_dir / (legacy or relative)


def resolve_rules_dir(kit_dir: Path) -> Path:
    return _config(kit_dir, "rules")


def resolve_rules_md(kit_dir: Path) -> Path:
    return resolve_rule_file(kit_dir, "AGENTS.md")


def resolve_rule_file(kit_dir: Path, filename: str) -> Path:
    return _config(kit_dir, f"rules/{filename}")


def resolve_agents_dir(kit_dir: Path) -> Path:
    return _config(kit_dir, "agents")


def resolve_agents_toml(kit_dir: Path) -> Path:
    return _config(kit_dir, "agents/agents.toml")


def resolve_workflows_dir(kit_dir: Path) -> Path:
    return _config(kit_dir, "workflows")


def resolve_mcp_dir(kit_dir: Path) -> Path:
    return _config(kit_dir, "mcp")


def resolve_claude_plugin_json(kit_dir: Path) -> Path:
    return _config(kit_dir, "claude-plugin/plugin.json", ".claude-plugin/plugin.json")


def resolve_skills_json(kit_dir: Path, for_write: bool = False) -> Path:
    path = kit_dir / "catalog" / "skills.json"
    return path if for_write or path.exists() or path.parent.is_dir() else kit_dir / "skills.json"


def resolve_router_index_json(kit_dir: Path) -> Path:
    return kit_dir / "catalog" / "router-index.json"


def is_incubator_skill_path(path: Path, skills_dir: Path) -> bool:
    return path.is_relative_to(skills_dir / "_incubator")


def skill_line_count(skill_dir_or_md: Path) -> int:
    md = skill_dir_or_md if skill_dir_or_md.name == "SKILL.md" else skill_dir_or_md / "SKILL.md"
    try:
        return len(md.read_text(encoding="utf-8", errors="replace").splitlines())
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
        return 0


def is_verified_skill(skill_dir_or_md: Path, min_lines: int = MIN_VERIFIED_SKILL_LINES) -> bool:
    md = skill_dir_or_md if skill_dir_or_md.name == "SKILL.md" else skill_dir_or_md / "SKILL.md"
    return ("_incubator" not in md.parts and md.is_file()
            and "_incubator" not in md.resolve().parts and skill_line_count(md) >= min_lines)


def iter_active_skill_mds(skills_dir: Path, verified_only: bool = False,
                          min_lines: int = MIN_VERIFIED_SKILL_LINES) -> list[Path]:
    """Scan exactly two levels, without following links into another skill tree."""
    if not skills_dir.is_dir():
        return []
    files = []
    with os.scandir(skills_dir) as categories:
        for category in categories:
            if category.name == "_incubator" or not category.is_dir(follow_symlinks=False):
                continue
            with os.scandir(category.path) as children:
                for skill in children:
                    if not skill.is_dir(follow_symlinks=False):
                        continue
                    md = Path(skill.path) / "SKILL.md"
                    try:
                        mode = md.lstat().st_mode
                    except FileNotFoundError:
                        continue
                    if not stat.S_ISREG(mode):
                        if not md.is_file() or "_incubator" in md.resolve().parts:
                            continue
                    if not verified_only or is_verified_skill(md, min_lines):
                        files.append(md)
    return sorted(files)
