"""
Safe Installation and Sync Planner.
Prevents destructive overwrites, detects conflicts, supports --dry-run, --backup, and --force.
Respects user-created skills and unmanaged customizations.
"""

import hashlib
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any

from core.manifest import ManifestManager, calculate_file_hash
from core.native import native_entries, render_native_config
from core.paths import (
    NATIVE_SKILLS_JSON, is_verified_skill, resolve_agents_dir, resolve_agents_toml,
    resolve_rule_file, resolve_rules_md, resolve_workflows_dir,
)
from core.presets import PRESETS
from core.security import validate_safe_destination

@dataclass
class FileOperation:
    src: Optional[Path]
    dst: Path
    action: str  # 'create', 'update', 'unchanged', 'conflict', 'skip'
    is_conflict: bool = False
    details: str = ""
    content: Optional[str] = None

@dataclass
class InstallationPlan:
    preset: str
    mode: str
    categories: List[str]
    host: str = "antigravity"
    operations: List[FileOperation] = field(default_factory=list)
    has_conflicts: bool = False
    installed_skills: List[str] = field(default_factory=list)

class InstallationPlanner:
    def __init__(
        self,
        kit_dir: Path,
        target_dir: Path,
        preset: str = "auto",
        copy: bool = False,
        force: bool = False,
        backup: bool = False,
        categories: Optional[List[str]] = None,
        host: str = "antigravity"
    ):
        self.kit_dir = kit_dir.resolve()
        self.target_dir = target_dir.resolve()
        self.preset = preset
        self.copy = copy
        self.force = force
        self.backup = backup
        self.host = host.lower()
        self.manifest_mgr = ManifestManager(self.target_dir)
        self.existing_manifest = self.manifest_mgr.load_manifest()

        if categories:
            self.categories = categories
        elif preset in PRESETS:
            self.categories = PRESETS[preset]
        else:
            self.categories = PRESETS.get("minimal", [])

    def _host_configs(self) -> List[Tuple[Path, Path]]:
        configs: List[Tuple[Path, Path]] = []
        workflows = resolve_workflows_dir(self.kit_dir)
        hosts = {"antigravity", "codex", "claude", "copilot", "cursor", "windsurf"} if self.host == "all" else {self.host}

        if hosts.intersection({"antigravity", "codex"}):
            configs.append((resolve_agents_toml(self.kit_dir), self.target_dir / ".agents" / "agents.toml"))
            configs.append((resolve_rules_md(self.kit_dir), self.target_dir / "AGENTS.md"))
        if "claude" in hosts:
            configs.append((resolve_rules_md(self.kit_dir), self.target_dir / "CLAUDE.md"))
        if "copilot" in hosts:
            configs.append((resolve_rule_file(self.kit_dir, "copilot-instructions.md"), self.target_dir / ".github" / "copilot-instructions.md"))
            hook_src = workflows / "hooks" / "context-mode.json"
            if hook_src.exists():
                configs.append((hook_src, self.target_dir / ".github" / "hooks" / "context-mode.json"))
            for profile in sorted((resolve_agents_dir(self.kit_dir) / "profiles").glob("*.agent.md")):
                configs.append((profile, self.target_dir / ".github" / "agents" / profile.name))

        template = workflows / "templates" / "CURSORRULES-TEMPLATE.md"
        for host, filename in (("cursor", ".cursorrules"), ("windsurf", ".windsurfrules")):
            if host in hosts and template.is_file():
                configs.append((template, self.target_dir / filename))

        for source, pattern, folder in (
            (workflows / "recipes", "*.md", "workflows"),
            (workflows / "templates", "*", "templates"),
            (self.kit_dir / "references", "**/*.md", "references"),
        ):
            for path in sorted(source.glob(pattern)):
                if path.is_file():
                    configs.append((path, self.target_dir / "docs" / folder / path.relative_to(source)))
        return configs

    def _plan_config(self, plan: InstallationPlan, src: Optional[Path], dst: Path,
                     content: Optional[str] = None):
        rel = str(dst.relative_to(self.target_dir))
        if not dst.exists() and not dst.is_symlink():
            action = "create"
        else:
            current = calculate_file_hash(dst)
            desired = (hashlib.sha256(content.encode()).hexdigest() if content is not None
                       else calculate_file_hash(src))
            previous = self.existing_manifest
            if current and current == desired:
                action = "unchanged"
            elif self.force or (current and previous and previous.managed_files.get(rel) == current):
                action = "update"
            else:
                action = "conflict"
                plan.has_conflicts = True
        plan.operations.append(FileOperation(
            src, dst, action, is_conflict=action == "conflict", content=content,
            details=f"User modified config detected at {rel}. Use --force or --backup to update."
            if action == "conflict" else f"{action} configuration file",
        ))

    def plan(self) -> InstallationPlan:
        plan = InstallationPlan(
            preset=self.preset,
            mode="native" if self.host == "antigravity" else ("copy" if self.copy else "symlink"),
            categories=self.categories,
            host=self.host,
        )
        skills = []
        for cat in dict.fromkeys(self.categories):
            if cat == "_incubator" or Path(cat).name != cat or cat == "..":
                continue
            category = self.kit_dir / "skills" / cat
            if category.is_dir():
                skills.extend(sorted(s for s in category.iterdir() if s.is_dir()))

        if self.host == "antigravity":
            entries = native_entries(skills, self.target_dir)
            plan.installed_skills = [name for entry in entries for name in entry["include_only"]]
            self._plan_config(plan, None, self.target_dir / NATIVE_SKILLS_JSON, render_native_config(entries))
        else:
            selected = {}
            for skill in skills:
                if is_verified_skill(skill):
                    selected.setdefault(skill.name, skill)
            plan.installed_skills = list(selected)
            for root in _installed_roots(self.target_dir, self.host):
                for name, skill in selected.items():
                    dst = root / name
                    previous = self.existing_manifest
                    if not dst.exists() and not dst.is_symlink():
                        action = "create"
                    elif dst.is_symlink() and dst.resolve() == skill.resolve() and not self.copy:
                        action = "unchanged"
                    elif self.force or (previous and not previous.native_mount
                                        and previous.host == self.host and name in previous.installed_skills):
                        action = "update"
                    else:
                        action = "conflict"
                        plan.has_conflicts = True
                    plan.operations.append(FileOperation(
                        skill, dst, action, is_conflict=action == "conflict",
                        details=f"Unmanaged skill exists at {dst}" if action == "conflict" else action,
                    ))

        # Remove only previously installed links that still point into the kit.
        previous = self.existing_manifest
        if previous and not previous.native_mount and previous.host == self.host:
            old_kit = Path(previous.kit_dir or self.kit_dir).resolve()
            obsolete = set(previous.installed_skills)
            if self.host != "antigravity":
                obsolete.difference_update(plan.installed_skills)
            for root in _installed_roots(self.target_dir, previous.host):
                for name in sorted(obsolete):
                    dst = root / name
                    if (dst.parent == root and dst.is_symlink()
                            and dst.resolve().is_relative_to(old_kit / "skills")):
                        plan.operations.append(FileOperation(None, dst, "remove"))

        for src, dst in self._host_configs():
            self._plan_config(plan, src, dst)
        return plan

    def execute(self, plan: InstallationPlan, dry_run: bool = False) -> Dict[str, Any]:
        results = {"created": 0, "updated": 0, "unchanged": 0, "conflicts": 0, "backed_up": 0}

        if dry_run:
            for op in plan.operations:
                if op.action == "create":
                    results["created"] += 1
                elif op.action in ("update", "remove"):
                    results["updated"] += 1
                elif op.action == "unchanged":
                    results["unchanged"] += 1
                elif op.is_conflict:
                    results["conflicts"] += 1
            return results

        if plan.has_conflicts and not (self.force or self.backup):
            raise RuntimeError("Installation aborted due to file conflicts. Use --backup or inspect conflicts.")

        validate_safe_destination(self.target_dir, self.manifest_mgr.manifest_path)
        for op in plan.operations:
            validate_safe_destination(self.target_dir, op.dst.parent)
            if op.src and not op.src.exists():
                raise FileNotFoundError(op.src)

        backup_dir = None
        if self.backup:
            backup_root = self.target_dir / ".agents" / "backups"
            validate_safe_destination(self.target_dir, backup_root)
            backup_root.mkdir(parents=True, exist_ok=True)
            backup_dir = Path(tempfile.mkdtemp(prefix="install-", dir=backup_root))

        managed_files = {}

        for op in plan.operations:
            if op.action == "unchanged":
                results["unchanged"] += 1
                if op.dst.is_file():
                    rel = str(op.dst.relative_to(self.target_dir))
                    managed_files[rel] = calculate_file_hash(op.dst)
                continue

            if op.is_conflict and not (self.force or self.backup):
                results["conflicts"] += 1
                continue

            op.dst.parent.mkdir(parents=True, exist_ok=True)

            # Backup if requested
            if self.backup and (op.dst.exists() or op.dst.is_symlink()):
                b_path = backup_dir / op.dst.relative_to(self.target_dir)
                b_path.parent.mkdir(parents=True, exist_ok=True)
                if op.dst.is_symlink():
                    b_path.symlink_to(os.readlink(op.dst))
                elif op.dst.is_file():
                    shutil.copy2(op.dst, b_path)
                elif op.dst.is_dir():
                    shutil.copytree(op.dst, b_path)
                results["backed_up"] += 1

            # Perform write
            if op.dst.is_symlink() or op.dst.is_file():
                op.dst.unlink(missing_ok=True)
            elif op.dst.is_dir():
                shutil.rmtree(op.dst)

            if op.content is not None:
                op.dst.write_text(op.content, encoding="utf-8")
                managed_files[str(op.dst.relative_to(self.target_dir))] = calculate_file_hash(op.dst)
            elif op.src:
                if op.src.is_dir():
                    if self.copy:
                        shutil.copytree(op.src, op.dst)
                    else:
                        op.dst.symlink_to(op.src)
                else:
                    shutil.copy2(op.src, op.dst)
                    rel = str(op.dst.relative_to(self.target_dir))
                    managed_files[rel] = calculate_file_hash(op.dst)

            if op.action == "create":
                results["created"] += 1
            else:
                results["updated"] += 1

        # Save manifest
        self.manifest_mgr.save_manifest(
            preset=self.preset,
            mode=plan.mode,
            categories=self.categories,
            installed_skills=plan.installed_skills,
            managed_files=managed_files,
            host=self.host,
            kit_dir=str(self.kit_dir),
        )

        return results


def _installed_roots(target: Path, host: str) -> List[Path]:
    if host == "all":
        return [target / ".agents" / "skills", target / ".claude" / "skills"]
    return [target / (".claude" if host == "claude" else ".agents") / "skills"]


def uninstall_managed(target_dir: Path, dry_run: bool = False) -> Dict[str, Any]:
    """Safely uninstall only Agents-kit managed files and skills recorded in the manifest."""
    target = target_dir.resolve()
    mgr = ManifestManager(target)
    validate_safe_destination(target, mgr.manifest_path)
    manifest = mgr.load_manifest()
    if not manifest:
        return {"found": False, "removed_skills": 0, "removed_files": 0}

    removed_skills = 0
    removed_files = 0
    skill_roots = [] if manifest.native_mount else _installed_roots(target, manifest.host)

    for skill_name in manifest.installed_skills:
        for root in skill_roots:
            dst = root / skill_name
            if dst.parent != root or not root.resolve().is_relative_to(target) or skill_name in (".", ".."):
                continue
            if dst.is_symlink() or dst.exists():
                removed_skills += 1
                if not dry_run:
                    if dst.is_symlink() or dst.is_file():
                        dst.unlink(missing_ok=True)
                    elif dst.is_dir():
                        shutil.rmtree(dst)

    for rel_path, expected_hash in manifest.managed_files.items():
        p = target / rel_path
        if (p.resolve().is_relative_to(target) and not p.is_symlink() and p.is_file()
                and calculate_file_hash(p) == expected_hash):
            removed_files += 1
            if not dry_run:
                p.unlink()

    if not dry_run and mgr.manifest_path.exists():
        mgr.manifest_path.unlink()

    return {"found": True, "removed_skills": removed_skills, "removed_files": removed_files}
