"""Read-only diagnosis and safe repair of Agents-kit installations."""

import json
import re
import shutil
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List

from core.manifest import ManifestManager, calculate_file_hash
from core.native import read_native_skills
from core.paths import (
    NATIVE_SKILLS_JSON, iter_active_skill_mds, resolve_agents_dir, resolve_mcp_dir,
    resolve_skills_json, resolve_workflows_dir,
)
from core.presets import CONTEXT_BUDGET_CRITICAL, CONTEXT_BUDGET_WARN
from core.registry import SkillRegistry, USING_PYYAML
from core.security import validate_skill_name

HARDCODED_PATH_RE = re.compile(r"(/home/[^/\"'\s]+|/Users/[^/\"'\s]+|[A-Za-z]:\\\\Users\\\\[^\\\\\"'\s]+)")


@dataclass
class ProjectHealth:
    status: str
    active_skills: int = 0
    broken_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    missing_files: List[str] = field(default_factory=list)
    modified_files: List[str] = field(default_factory=list)
    invalid_paths: List[str] = field(default_factory=list)
    extra_skills: List[str] = field(default_factory=list)
    instructions_present: bool = False
    context_budget_status: str = "OK"
    detected_hosts: List[str] = field(default_factory=list)
    host: str = "antigravity"
    warnings: List[str] = field(default_factory=list)

    @property
    def healthy(self) -> bool:
        return self.status in ("SOURCE", "MANAGED", "UNMANAGED") and not (
            self.broken_skills or self.missing_skills or self.missing_files
            or self.modified_files or self.invalid_paths
        )

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["healthy"] = self.healthy
        return data


def _budget_status(skill_count: int) -> str:
    if skill_count >= CONTEXT_BUDGET_CRITICAL:
        return "CRITICAL"
    if skill_count >= CONTEXT_BUDGET_WARN:
        return "WARN"
    return "OK"


def inspect_project(project: Path, kit_dir: Path) -> ProjectHealth:
    """Inspect only local files; never repair or change the installation."""
    project = project.expanduser().resolve()
    if not project.is_dir():
        return ProjectHealth(status="INVALID_TARGET")

    detected_hosts: List[str] = []
    for marker, host_label in (
        ("AGENTS.md", "antigravity/codex"),
        ("CLAUDE.md", "claude"),
        (".cursorrules", "cursor"),
        (".windsurfrules", "windsurf"),
        (".github/copilot-instructions.md", "copilot"),
    ):
        if (project / marker).is_file():
            detected_hosts.append(host_label)

    native = (project / NATIVE_SKILLS_JSON).is_file()
    invalid_paths = []
    mounts = []
    if native:
        detected_hosts.append("antigravity")
        try:
            mounts = read_native_skills(project)
        except (OSError, ValueError) as exc:
            invalid_paths.append(f"{NATIVE_SKILLS_JSON}: {exc}")

    manifest_manager = ManifestManager(project)
    manifest_path = manifest_manager.manifest_path
    manifest = manifest_manager.load_manifest()

    host = manifest.host if manifest else "antigravity"
    skill_roots = [project / ".agents" / "skills", project / ".claude" / "skills"]
    entries = list(mounts)
    warnings = []
    for root in skill_roots:
        if not root.is_dir():
            continue
        legacy = list(root.iterdir())
        if root == skill_roots[0]:
            symlinks = sum(entry.is_symlink() for entry in legacy)
            if symlinks > 25:
                warnings.append(f"Legacy .agents/skills/ contains {symlinks} symlinks (limit 25)")
            if native:
                continue
        entries.extend(legacy)

    active_names = {entry.name for entry in entries if (entry / "SKILL.md").is_file()}
    broken = sorted({entry.name for entry in entries if not (entry / "SKILL.md").is_file()})

    if project == kit_dir.resolve():
        status = "SOURCE"
    elif manifest_path.exists() and manifest is None:
        status = "INVALID"
    elif manifest:
        status = "MANAGED" if manifest.installed_skills else "INCOMPLETE"
    elif entries or native:
        status = "UNMANAGED"
    else:
        status = "UNINSTALLED"

    health = ProjectHealth(
        status=status,
        active_skills=len(active_names),
        broken_skills=broken,
        warnings=warnings,
        invalid_paths=invalid_paths,
        instructions_present=any((project / f).is_file() for f in ("AGENTS.md", "CLAUDE.md", ".cursorrules", ".windsurfrules")),
        context_budget_status=_budget_status(len(active_names)),
        detected_hosts=detected_hosts,
        host=host,
    )
    if manifest:
        for name in manifest.installed_skills:
            try:
                validate_skill_name(name)
            except ValueError:
                health.invalid_paths.append(name)
                continue
            if name not in active_names:
                health.missing_skills.append(name)
        health.missing_skills.sort()
        health.extra_skills = sorted(
            name for name in active_names if name not in manifest.installed_skills
        )
        for relative_path, expected_hash in manifest.managed_files.items():
            path = (project / relative_path).resolve()
            if not path.is_relative_to(project):
                health.invalid_paths.append(relative_path)
            elif not path.is_file():
                health.missing_files.append(relative_path)
            elif calculate_file_hash(path) != expected_hash:
                health.modified_files.append(relative_path)
    return health


def inspect_kit_environment(kit_dir: Path) -> Dict[str, Any]:
    """Inspect CLI dependencies, dynamic catalog integrity, MCP portability, and host globals."""
    kit_dir = kit_dir.resolve()
    registry = SkillRegistry(kit_dir)
    registry.load_catalog()
    validation = registry.validate_registry()

    skill_count = registry.get_total_count()
    agent_count = len(list((resolve_agents_dir(kit_dir) / "profiles").glob("*.agent.md")))
    workflows = resolve_workflows_dir(kit_dir)
    recipe_count = len(list((workflows / "recipes").glob("*.md")))
    template_count = len([t for t in (workflows / "templates").glob("*") if t.is_file()])
    ref_count = len(list((kit_dir / "references").glob("**/*.md")))

    skills_json_path = resolve_skills_json(kit_dir)
    catalog_paths = set()
    skills_json_count = None
    if skills_json_path.is_file():
        try:
            data = json.loads(skills_json_path.read_text(encoding="utf-8"))
            skills_json_count = len(data["skills"])
            catalog_paths = {item["path"] for item in data["skills"]}
        except Exception:
            skills_json_count = -1

    mcp_portability_warnings: List[str] = []
    servers_file = resolve_mcp_dir(kit_dir) / "servers.json"
    if servers_file.is_file():
        text = servers_file.read_text(encoding="utf-8", errors="ignore")
        for match in HARDCODED_PATH_RE.findall(text):
            mcp_portability_warnings.append(f"Hardcoded machine path in mcp/servers.json: {match}")

    global_codex_rules = Path.home() / ".codex" / "AGENTS.md"
    codex_routing = global_codex_rules.is_file() and "Automatic" in global_codex_rules.read_text(
        encoding="utf-8", errors="ignore"
    )
    antigravity_plugins_dir = Path.home() / ".gemini" / "config" / "plugins"
    antigravity_plugins = sorted(p.name for p in antigravity_plugins_dir.iterdir()) if antigravity_plugins_dir.is_dir() else []

    tools_status = {
        name: shutil.which(cmd)
        for name, cmd in {
            "git": "git",
            "python3": "python3",
            "node": "node",
            "context-mode": "context-mode",
            "docker": "docker",
        }.items()
    }

    active_paths = {skill.rel_path for skill in registry.list_all()}
    catalog_synced = skills_json_count is None or (
        skills_json_count == skill_count and active_paths == catalog_paths
    )
    # The native bootstrap router may be mounted separately from the exported catalog.
    router = "skills/ops-guardrails/agents-kit-router/SKILL.md"
    standalone_router = False
    if (skills_json_count == skill_count - 1 and active_paths - catalog_paths == {router}
            and (kit_dir / NATIVE_SKILLS_JSON).is_file()):
        try:
            standalone_router = (kit_dir / router).parent in read_native_skills(kit_dir)
        except (OSError, ValueError):
            pass
    kit_healthy = (
        sys.version_info >= (3, 11)
        and skill_count > 0
        and agent_count > 0
        and recipe_count > 0
        and template_count > 0
        and ref_count > 0
        and (catalog_synced or standalone_router)
        and not validation.missing_dependencies
        and not validation.broken_paths
        and not validation.circular_dependencies
    )

    return {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "pyyaml_installed": USING_PYYAML,
        "tools": tools_status,
        "catalog": {
            "skills": skill_count,
            "incubator_skills": len(iter_active_skill_mds(kit_dir / "skills" / "_incubator")),
            "skills_json": skills_json_count,
            "skills_json_synced": catalog_synced,
            "agents": agent_count,
            "recipes": recipe_count,
            "templates": template_count,
            "references": ref_count,
            "missing_dependencies": validation.missing_dependencies,
            "broken_paths": validation.broken_paths,
            "circular_dependencies": validation.circular_dependencies,
        },
        "mcp_portability_warnings": mcp_portability_warnings,
        "codex_global_routing": codex_routing,
        "antigravity_plugins": antigravity_plugins,
        "kit_healthy": kit_healthy,
    }


def repair_project(project: Path, kit_dir: Path, dry_run: bool = False) -> Dict[str, Any]:
    """Safely repair broken skill symlinks in a managed or unmanaged project."""
    project = project.expanduser().resolve()
    kit_dir = kit_dir.resolve()
    registry = SkillRegistry(kit_dir)
    registry.load_catalog()

    repaired: List[str] = []
    unresolvable: List[str] = []

    for skills_dir in (project / ".agents" / "skills", project / ".claude" / "skills"):
        if not skills_dir.is_dir():
            continue
        for entry in sorted(skills_dir.iterdir()):
            if entry.is_symlink() and not (entry / "SKILL.md").is_file():
                meta = registry.get_skill(entry.name)
                if meta and meta.full_path.parent.is_dir():
                    repaired.append(entry.name)
                    if not dry_run:
                        entry.unlink()
                        entry.symlink_to(meta.full_path.parent)
                else:
                    unresolvable.append(entry.name)

    return {
        "dry_run": dry_run,
        "repaired_symlinks": repaired,
        "unresolvable": unresolvable,
    }
