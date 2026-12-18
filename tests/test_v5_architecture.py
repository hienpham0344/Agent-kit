"""v5 integration tests. All generated skills, indexes, plugins and installs live in tmp_path."""

import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

import pytest

from core import paths
from core.agent_router import AgentRegistry
from core.doctor import inspect_kit_environment, inspect_project
from core.hosts.adapters import AntigravityHostAdapter
from core.manifest import ManifestManager
from core.planner import InstallationPlanner, uninstall_managed
from core.registry import SkillRegistry
from core.skill_index import route_skills
from tools.pack_builder import EXTERNAL_PLUGIN_DUPLICATES, build_packs
from tools.quarantine_stubs import quarantine_stubs
from tools.skill_linter import lint_all_skills, lint_skills

ROOT = Path(__file__).resolve().parents[1]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def skill(kit, category, name, lines=45, description="Test skill for projects"):
    folder = kit / "skills" / category / name
    header = f"---\nname: {name}\ndescription: {description}\ntags: [API, api]\nkeywords: [OAuth]\n---\n"
    write(folder / "SKILL.md", header + "body\n" * (lines - len(header.splitlines())))
    return folder


@pytest.fixture
def kit(tmp_path):
    root = tmp_path / "kit"
    write(root / "configs/agents/agents.toml", '[agents.test]\nname = "Test"\n')
    write(root / "configs/rules/AGENTS.md", "# Project rules")
    return root


@pytest.fixture
def cli_kit(kit):
    for folder in ("bin", "core", "tools"):
        shutil.copytree(ROOT / folder, kit / folder, ignore=shutil.ignore_patterns("__pycache__"))
    return kit


def run(kit, *args):
    return subprocess.run([str(kit / "bin/agents-kit"), *args], cwd=kit, check=True,
                          capture_output=True, text=True).stdout


def test_paths_prefer_v5_and_fall_back_per_file(tmp_path):
    root = tmp_path
    for name, resolver in (
        ("rules", paths.resolve_rules_dir), ("agents", paths.resolve_agents_dir),
        ("workflows", paths.resolve_workflows_dir), ("mcp", paths.resolve_mcp_dir),
    ):
        (root / name).mkdir()
        assert resolver(root) == root / name
        (root / "configs" / name).mkdir(parents=True)
        assert resolver(root) == root / "configs" / name

    for name, resolver in (
        ("rules/AGENTS.md", paths.resolve_rules_md),
        ("rules/extra.md", lambda p: paths.resolve_rule_file(p, "extra.md")),
        ("agents/agents.toml", paths.resolve_agents_toml),
        (".claude-plugin/plugin.json", paths.resolve_claude_plugin_json),
    ):
        legacy = write(root / name, "legacy")
        assert resolver(root) == legacy
        preferred = write(root / "configs" / name.lstrip("."), "v5")
        assert resolver(root) == preferred

    old = write(root / "skills.json", "{}")
    catalog = root / "catalog/skills.json"
    assert paths.resolve_skills_json(root) == old
    assert paths.resolve_skills_json(root, for_write=True) == catalog
    catalog.parent.mkdir()
    assert paths.resolve_skills_json(root) == catalog
    write(catalog, "{}")
    assert paths.resolve_skills_json(root) == catalog
    assert paths.resolve_router_index_json(root) == root / "catalog/router-index.json"


def test_active_discovery_and_registry_filters(kit):
    good = skill(kit, "stacks", "good")
    stub = skill(kit, "stacks", "stub", 44)
    old = skill(kit, "_incubator/stacks", "archived", 80)
    nested = skill(good, "extras", "child")
    assert paths.skill_line_count(good) == paths.skill_line_count(good / "SKILL.md") == 45
    assert paths.is_verified_skill(good) and not paths.is_verified_skill(stub)
    assert not paths.is_verified_skill(old) and not paths.is_verified_skill(kit / "missing")
    assert paths.is_incubator_skill_path(old, kit / "skills")
    assert not paths.is_incubator_skill_path(nested, kit / "skills")
    assert paths.iter_active_skill_mds(kit / "skills", verified_only=True) == [good / "SKILL.md"]
    assert paths.iter_active_skill_mds(kit / "skills", True, 44) == [good / "SKILL.md", stub / "SKILL.md"]
    registry = SkillRegistry(kit)
    assert {s.name for s in registry.list_all()} == {"good", "stub"}
    assert registry.get_skill("stub").line_count == 44
    assert not registry.get_skill("stub").is_verified
    assert [s.name for s in registry.get_verified_skills()] == ["good"]
    registry.load_catalog(include_incubator=True)
    assert registry.get_total_count() == 3
    assert not registry.get_skill("archived").is_verified
    registry.load_catalog(verified_only=True)
    assert [s.name for s in registry.list_all()] == ["good"]
    registry.load_catalog()
    assert registry.get_total_count() == 2
    report = inspect_kit_environment(kit)["catalog"]
    assert report["skills"] == 2 and report["incubator_skills"] == 1


def test_targeted_linter_and_cli(cli_kit):
    kit = cli_kit
    router = skill(kit, "ops-guardrails", "agents-kit-router")
    another = skill(kit, "ops-guardrails", "another")
    write(kit / "skills/_incubator/stacks/invalid/SKILL.md", "invalid")
    assert lint_all_skills(kit)["total_scanned"] == 2
    assert lint_all_skills(kit, include_incubator=True)["errors"]
    assert lint_skills([router, another / "SKILL.md", router.parent], kit)["total_scanned"] == 2
    result = subprocess.run([sys.executable, "tools/skill_linter.py", "skills/ops-guardrails/agents-kit-router"],
                            cwd=kit, text=True, capture_output=True, check=True)
    assert "Total skills scanned : 1" in result.stdout and "Errors found         : 0" in result.stdout
    write(another / "SKILL.md", "invalid")
    result = subprocess.run([sys.executable, "tools/skill_linter.py", str(router), str(another)],
                            cwd=kit, text=True, capture_output=True)
    assert result.returncode == 1 and "Errors found         : 1" in result.stdout
    assert lint_skills([kit / "absent"], kit)["errors"]


def test_three_tier_and_legacy_agents(kit):
    tiers = ["agents", "gemini_native_roles", "codex_offload_profiles", "specialist_blueprints"]
    write(kit / "configs/agents/agents.toml", "".join(
        f'[{tier}]\nversion = 3\n[{tier}.role{i}]\nname = "Name {i}"\nskills = ["tool"]\n'
        for i, tier in enumerate(tiers)))
    skill(kit, "stacks", "tool")
    agents = AgentRegistry(kit)
    assert {a.id for a in agents.list_all()} == {f"role{i}" for i in range(4)}
    assert all(a.is_ready for a in agents.list_all())


def test_quarantine_modes_and_nested_skills(cli_kit):
    kit = cli_kit
    verified = skill(kit, "planning-grilling", "spec-forge", 45, "Database tooling " * 18)
    nested = write(verified / "skills/child/SKILL.md", "short")
    stub = skill(kit, "stacks", "stub", 44)
    archived = skill(kit, "_incubator/old", "history", 90)
    index = paths.resolve_router_index_json(kit)
    dry = run(kit, "quarantine-stubs", "--dry-run")
    assert "Would move skills/stacks/stub" in dry and "child" not in dry
    assert stub.is_dir() and not index.exists()
    custom = kit / "preview/index.json"
    run(kit, "quarantine-stubs", "--dry-run", "--output", str(custom))
    assert custom.is_file() and not index.exists() and stub.is_dir()

    subprocess.run([sys.executable, "-S", "tools/quarantine_stubs.py", "--kit-dir", str(kit),
                    "--index-only"], cwd=kit, capture_output=True, check=True)
    assert stub.is_dir() and archived.is_dir()
    data = json.loads(index.read_text())
    assert data == json.loads(custom.read_text())
    assert data["version"] == "5.0.0" and data["min_verified_lines"] == 45
    assert data["incubator_count"] == 2 and data["verified_count"] == 1
    row, = data["skills"]
    assert row["tier"] == "verified" and row["line_count"] == 45
    assert row["path"] == "skills/planning-grilling/spec-forge/SKILL.md"
    assert 0 < len(row["summary"]) <= 160 and "\n" not in row["summary"]
    assert {"api", "oauth", "database", "spec", "forge", "planning-grilling"} <= set(row["keywords"])
    assert len(row["keywords"]) == len(set(row["keywords"])) <= 16
    assert all(term == term.lower() for term in row["keywords"])

    dst = kit / "skills/_incubator/stacks/stub"
    write(dst / "preserved.txt", "keep")
    write(dst / "SKILL.md", "previous")
    original = (stub / "SKILL.md").read_text()
    run(kit, "quarantine-stubs")
    assert not stub.exists() and (dst / "SKILL.md").read_text() == original
    assert (dst / "preserved.txt").read_text() == "keep"
    assert nested.is_file() and archived.is_dir()
    assert json.loads(index.read_text()) == data
    assert quarantine_stubs(kit)["moved"] == []
    assert quarantine_stubs(kit, min_lines=46, dry_run=True)["verified_count"] == 0


def test_quarantine_moves_whole_package_and_rejects_symlink_target(kit):
    skill(kit, "stacks", "kept", 50)
    stub = skill(kit, "stacks", "short", 10)
    write(stub / "scripts/run.py", "# asset")
    quarantine_stubs(kit)
    assert (kit / "skills/_incubator/stacks/short/scripts/run.py").is_file()
    synced = json.loads((kit / "catalog/skills.json").read_text())
    assert [item["name"] for item in synced["skills"]] == ["kept"]
    other = skill(kit, "stacks", "other", 15)
    (kit / "skills/_incubator/stacks/other").symlink_to(kit)
    with pytest.raises(ValueError):
        quarantine_stubs(kit)
    assert other.is_dir()


def test_seven_verified_packs_are_bounded_and_disjoint(cli_kit, tmp_path):
    kit = cli_kit
    out = tmp_path / "plugins"
    categories = {
        "agents-kit-core": ("ops-guardrails", "agents-kit-router"),
        "agents-kit-frontend": ("frontend-mastery", "frontend"),
        "agents-kit-backend": ("stacks", "backend"),
        "agents-kit-ai-mcp": ("other", "mcp-builder"),
        "agents-kit-cloud-sre": ("cloud-custom", "cloud"),
        "agents-kit-security": ("security-custom", "security"),
        "agents-kit-docs-data": ("data-custom", "data"),
    }
    for category, name in categories.values():
        skill(kit, category, name, 100)
    for i in range(32):
        skill(kit, "frontend-mastery", f"ui-{i:02}", 45 + i)
    skill(kit, "design-uiux", "late-category", 300)
    skill(kit, "stacks", "short", 44)
    skill(kit, "_incubator/stacks", "cold", 120)
    skill(kit, "ai-llm", "backend")
    for name in EXTERNAL_PLUGIN_DUPLICATES:
        skill(kit, "stacks", name, 250)

    result = build_packs(kit, out)
    assert set(result["packs"]) == set(categories) == {p.name for p in out.iterdir()}
    names = set()
    for pack, (_, expected) in categories.items():
        root = out / pack
        assert json.loads((root / "plugin.json").read_text())["name"] == pack
        assert not (root / "rules").exists()
        links = list((root / "skills").iterdir())
        assert 1 <= len(links) <= 22
        assert expected in {link.name for link in links}
        for link in links:
            assert link.is_symlink() and not os.path.isabs(os.readlink(link))
            assert paths.is_verified_skill(link.resolve())
            assert link.name not in names
            names.add(link.name)
    assert not names.intersection(EXTERNAL_PLUGIN_DUPLICATES | {"short", "cold", "late-category"})
    assert len(names) == result["total_skills"]
    frontend = result["packs"]["agents-kit-frontend"]
    assert frontend["count"] == 22 and frontend["skills"][-1] == "ui-11"
    copied = json.loads(run(kit, "build-packs", "--output-dir", str(out), "--max-per-pack", "1", "--copy", "--json"))
    assert copied["total_skills"] == 7
    for pack in categories:
        entry, = (out / pack / "skills").iterdir()
        assert not entry.is_symlink() and (entry / "SKILL.md").is_file()


def test_native_adapter_and_planner_filter_and_limit(kit, tmp_path):
    skills = [skill(kit, "stacks", f"service-{i:02}") for i in range(30)]
    router = skill(kit, "ops-guardrails", "agents-kit-router")
    invalid = [skill(kit, "_incubator/stacks", "hidden", 70), skill(kit, "stacks", "short", 44)]
    adapter = AntigravityHostAdapter(kit, kit)
    adapter.generate_configs(invalid + skills[:2] + skills + [router])
    config = kit / ".agents/skills.json"
    entries = json.loads(config.read_text())["entries"]
    assert entries == [
        {"path": "skills/ops-guardrails", "include_only": ["agents-kit-router"]},
        {"path": "skills/stacks", "include_only": [s.name for s in skills[:24]]},
    ]
    assert not (kit / ".agents/skills").exists()
    assert inspect_project(kit, kit).active_skills == 25
    adapter.generate_configs(skills + [router], max_skills=1)
    assert json.loads(config.read_text())["entries"] == entries[:1]

    target = tmp_path / "target"
    planner = InstallationPlanner(kit, target, categories=["stacks", "_incubator", "ops-guardrails"])
    plan = planner.plan()
    planner.execute(plan, dry_run=True)
    assert not target.exists()
    planner.execute(plan)
    config = target / ".agents/skills.json"
    mounted = json.loads(config.read_text())["entries"]
    assert all(Path(item["path"]).is_absolute() for item in mounted)
    assert [e["include_only"] for e in mounted] == [e["include_only"] for e in entries]
    assert inspect_project(target, kit).healthy
    config.write_text('{"entries":[]}')
    planner = InstallationPlanner(kit, target, categories=["stacks"])
    assert planner.plan().has_conflicts
    with pytest.raises(RuntimeError):
        planner.execute(planner.plan())
    assert config.read_text() == '{"entries":[]}'


@pytest.mark.parametrize(("host", "folder"), [("claude", ".claude"), ("codex", ".agents")])
def test_non_native_planner_excludes_stubs(kit, tmp_path, host, folder):
    skill(kit, "stacks", "active")
    skill(kit, "stacks", "stub", 44)
    skill(kit, "_incubator/stacks", "hidden", 55)
    target = tmp_path / "target"
    planner = InstallationPlanner(kit, target, host=host, categories=["stacks", "_incubator"])
    planner.execute(planner.plan())
    link, = (target / folder / "skills").iterdir()
    assert link.is_symlink() and link.name == "active"
    manifest = ManifestManager(target).load_manifest()
    assert manifest.installed_skills == ["active"]
    assert uninstall_managed(target)["removed_skills"] == 1
    assert not link.is_symlink()


def test_route_fallback_and_indexed_cli(cli_kit):
    kit = cli_kit
    for i in range(100):
        skill(kit, "stacks", f"postgres-{i:02}", 45 + i, "Tune database queries")
    skill(kit, "stacks", "postgres", 44)
    skill(kit, "_incubator/stacks", "postgres-hidden", 200)
    skill(kit, "stacks", "other", 45, "Postgres tuning")
    index = paths.resolve_router_index_json(kit)
    start = time.perf_counter()
    fallback = route_skills(kit, "postgres")
    assert time.perf_counter() - start < 0.05
    assert json.loads(run(kit, "route", "postgres", "--json")) == fallback
    assert not index.exists()
    quarantine_stubs(kit, index_only=True)
    assert fallback == route_skills(kit, "postgres")
    assert [r["name"] for r in fallback] == [f"postgres-{i}" for i in range(99, 94, -1)]
    assert route_skills(kit, "nonexistent") == []
    assert json.loads(run(kit, "route", "postgres", "--json", "--top", "2")) == fallback[:2]
    noop_timings = []
    for _ in range(3):
        start = time.perf_counter()
        subprocess.run([sys.executable, "-S", "-c", ""], check=True)
        noop_timings.append(time.perf_counter() - start)
    timings = []
    for _ in range(5):
        start = time.perf_counter()
        lines = run(kit, "route", "postgres").splitlines()
        timings.append(time.perf_counter() - start)
        assert lines == [f"{r['path']}  {r['summary']}" for r in fallback]
    assert statistics.median(timings) < max(0.05, statistics.median(noop_timings) + 0.035), timings


def test_export_catalog_default_skips_incubator(cli_kit):
    kit = cli_kit
    skill(kit, "stacks", "active")
    skill(kit, "_incubator/stacks", "hidden", 50)
    run(kit, "export-skills-json")
    data = json.loads((kit / "catalog/skills.json").read_text())
    assert [item["name"] for item in data["skills"]] == ["active"]
    assert not (kit / "skills.json").exists()


def test_legacy_migration_removes_only_managed_kit_links(kit, tmp_path):
    target = tmp_path / "target"
    root = target / ".agents/skills"
    root.mkdir(parents=True)
    active = skill(kit, "stacks", "active")
    stub = skill(kit, "stacks", "stub", 10)
    user = skill(tmp_path / "user", "custom", "personal")
    for folder in (active, stub, user):
        (root / folder.name).symlink_to(folder)
    manager = ManifestManager(target)
    manager.save_manifest(preset="minimal", mode="symlink", categories=["stacks"],
                          installed_skills=["active", "stub"], managed_files={},
                          version="4.4.0", kit_dir=str(kit))
    planner = InstallationPlanner(kit, target, categories=["stacks"])
    planner.execute(planner.plan())
    assert [link.name for link in root.iterdir()] == ["personal"]
    assert manager.load_manifest().installed_skills == ["active"]
    assert manager.load_manifest().native_mount
    assert inspect_project(target, kit).healthy
    uninstall_managed(target)
    assert (root / "personal").resolve() == user
    assert (active / "SKILL.md").exists() and (stub / "SKILL.md").exists()


def test_link_to_incubator_cannot_reactivate_archived_skill(kit):
    archived = skill(kit, "_incubator/stacks", "archived", 80)
    category = kit / "skills/stacks"
    category.mkdir()
    alias = category / "alias"
    alias.symlink_to(archived)
    assert not paths.is_verified_skill(alias)
    assert not paths.iter_active_skill_mds(kit / "skills")
    assert SkillRegistry(kit).get_total_count() == 0
    assert not route_skills(kit, "archived")
    assert build_packs(kit)["total_skills"] == 0


@pytest.mark.parametrize("entry", [
    {"path": "absent", "include_only": ["gone"]},
    {"path": ".", "include_only": ["../other"]},
    {"path": ".", "include_only": "wrong type"},
])
def test_doctor_rejects_invalid_native_mounts(kit, tmp_path, entry):
    project = tmp_path / "project"
    write(project / ".agents/skills.json", json.dumps({"entries": [entry]}))
    health = inspect_project(project, kit)
    assert not health.healthy and health.invalid_paths
    assert "antigravity" in health.detected_hosts
