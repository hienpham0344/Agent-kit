"""Antigravity's filtered category mounts, shared by installation and diagnostics."""

import json
from pathlib import Path
from typing import List

from core.paths import NATIVE_SKILLS_JSON, is_verified_skill
from core.security import validate_skill_name


def native_entries(skills: List[Path], target_dir: Path, max_skills: int = 25) -> list[dict]:
    target = target_dir.resolve()
    groups = {}
    seen = set()
    for skill in sorted(skills, key=lambda path: path.name != "agents-kit-router"):
        if len(seen) >= max_skills:
            break
        if skill.name in seen or not is_verified_skill(skill):
            continue
        category = skill.parent.resolve()
        path = category.relative_to(target).as_posix() if category.is_relative_to(target) else str(category)
        groups.setdefault(path, []).append(skill.name)
        seen.add(skill.name)
    return [{"path": path, "include_only": names} for path, names in groups.items()]


def render_native_config(entries: list[dict]) -> str:
    return json.dumps({"entries": entries}, ensure_ascii=False, indent=2) + "\n"


def read_native_skills(project: Path) -> List[Path]:
    """Read explicit mounts without expanding an entire category on malformed input."""
    data = json.loads((project / NATIVE_SKILLS_JSON).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError("Expected an entries array")
    result = []
    for entry in data["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not entry["path"]:
            raise ValueError("Missing category path")
        category = project / entry["path"]
        names = entry.get("include_only")
        if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
            raise ValueError("Expected an include_only array of skill names")
        if not category.is_dir():
            raise ValueError(f"Missing category: {category}")
        result.extend(category / validate_skill_name(name) for name in names)
    return result
