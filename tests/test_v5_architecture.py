"""v5 integration tests. All generated skills, indexes, plugins and installs live in temporary directories."""

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from core import paths
from core.agent_router import AgentRegistry, AgentRouter
from core.doctor import inspect_kit_environment, inspect_project
from core.hosts.adapters import AntigravityHostAdapter
from core.intent import extract_intents, has_term
from core.manifest import ManifestManager
from core.planner import InstallationPlanner, uninstall_managed
from core.registry import SkillRegistry
from core.routing import SkillRouter
from core.skill_index import route_skills
from tools.pack_builder import EXTERNAL_PLUGIN_DUPLICATES, PACK_DESCRIPTIONS, PACKS, build_packs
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


def run(kit, *args):
    return subprocess.run([str(kit / "bin/agents-kit"), *args], cwd=kit, check=True,
                          capture_output=True, text=True).stdout


class TestV5Architecture(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.tmp_path = Path(temp_dir.name)
        self.kit = self.tmp_path / "kit"
        write(self.kit / "configs/agents/agents.toml", '[agents.test]\nname = "Test"\n')
        write(self.kit / "configs/rules/AGENTS.md", "# Project rules")

    def prepare_cli(self):
        for folder in ("bin", "core", "tools"):
            shutil.copytree(ROOT / folder, self.kit / folder, ignore=shutil.ignore_patterns("__pycache__"))
        return self.kit

    def test_paths_prefer_v5_and_fall_back_per_file(self):
        root = self.tmp_path
        for name, resolver in (
            ("rules", paths.resolve_rules_dir), ("agents", paths.resolve_agents_dir),
            ("workflows", paths.resolve_workflows_dir), ("mcp", paths.resolve_mcp_dir),
        ):
            (root / name).mkdir()
            self.assertEqual(resolver(root), root / name)
            (root / "configs" / name).mkdir(parents=True)
            self.assertEqual(resolver(root), root / "configs" / name)

        for name, resolver in (
            ("rules/AGENTS.md", paths.resolve_rules_md),
            ("rules/extra.md", lambda p: paths.resolve_rule_file(p, "extra.md")),
            ("agents/agents.toml", paths.resolve_agents_toml),
            (".claude-plugin/plugin.json", paths.resolve_claude_plugin_json),
        ):
            legacy = write(root / name, "legacy")
            self.assertEqual(resolver(root), legacy)
            preferred = write(root / "configs" / name.lstrip("."), "v5")
            self.assertEqual(resolver(root), preferred)

        old = write(root / "skills.json", "{}")
        catalog = root / "catalog/skills.json"
        self.assertEqual(paths.resolve_skills_json(root), old)
        self.assertEqual(paths.resolve_skills_json(root, for_write=True), catalog)
        catalog.parent.mkdir()
        self.assertEqual(paths.resolve_skills_json(root), catalog)
        write(catalog, "{}")
        self.assertEqual(paths.resolve_skills_json(root), catalog)
        self.assertEqual(paths.resolve_router_index_json(root), root / "catalog/router-index.json")

    def test_active_discovery_and_registry_filters(self):
        kit = self.kit
        good = skill(kit, "stacks", "good")
        stub = skill(kit, "stacks", "stub", 44)
        old = skill(kit, "_incubator/stacks", "archived", 80)
        nested = skill(good, "extras", "child")
        self.assertEqual(paths.skill_line_count(good), 45)
        self.assertEqual(paths.skill_line_count(good / "SKILL.md"), 45)
        self.assertTrue(paths.is_verified_skill(good))
        self.assertFalse(paths.is_verified_skill(stub))
        self.assertFalse(paths.is_verified_skill(old))
        self.assertFalse(paths.is_verified_skill(kit / "missing"))
        self.assertTrue(paths.is_incubator_skill_path(old, kit / "skills"))
        self.assertFalse(paths.is_incubator_skill_path(nested, kit / "skills"))
        self.assertEqual(paths.iter_active_skill_mds(kit / "skills", verified_only=True), [good / "SKILL.md"])
        self.assertEqual(paths.iter_active_skill_mds(kit / "skills", True, 44), [good / "SKILL.md", stub / "SKILL.md"])
        registry = SkillRegistry(kit)
        self.assertEqual({s.name for s in registry.list_all()}, {"good", "stub"})
        self.assertEqual(registry.get_skill("stub").line_count, 44)
        self.assertFalse(registry.get_skill("stub").is_verified)
        self.assertEqual([s.name for s in registry.get_verified_skills()], ["good"])
        registry.load_catalog(include_incubator=True)
        self.assertEqual(registry.get_total_count(), 3)
        self.assertFalse(registry.get_skill("archived").is_verified)
        registry.load_catalog(verified_only=True)
        self.assertEqual([s.name for s in registry.list_all()], ["good"])
        registry.load_catalog()
        self.assertEqual(registry.get_total_count(), 2)
        report = inspect_kit_environment(kit)["catalog"]
        self.assertEqual(report["skills"], 2)
        self.assertEqual(report["incubator_skills"], 1)

    def test_targeted_linter_and_cli(self):
        kit = self.prepare_cli()
        router = skill(kit, "ops-guardrails", "agents-kit-router")
        another = skill(kit, "ops-guardrails", "another")
        write(kit / "skills/_incubator/stacks/invalid/SKILL.md", "invalid")
        self.assertEqual(lint_all_skills(kit)["total_scanned"], 2)
        self.assertTrue(lint_all_skills(kit, include_incubator=True)["errors"])
        self.assertEqual(lint_skills([router, another / "SKILL.md", router.parent], kit)["total_scanned"], 2)
        result = subprocess.run([sys.executable, "tools/skill_linter.py", "skills/ops-guardrails/agents-kit-router"],
                                cwd=kit, text=True, capture_output=True, check=True)
        self.assertIn("Total skills scanned : 1", result.stdout)
        self.assertIn("Errors found         : 0", result.stdout)
        write(another / "SKILL.md", "invalid")
        result = subprocess.run([sys.executable, "tools/skill_linter.py", str(router), str(another)],
                                cwd=kit, text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Errors found         : 1", result.stdout)
        self.assertTrue(lint_skills([kit / "absent"], kit)["errors"])

    def test_three_tier_and_legacy_agents(self):
        kit = self.kit
        tiers = ["agents", "gemini_native_roles", "codex_offload_profiles", "specialist_blueprints"]
        write(kit / "configs/agents/agents.toml", "".join(
            f'[{tier}]\nversion = 3\n[{tier}.role{i}]\nname = "Name {i}"\nskills = ["tool"]\n'
            for i, tier in enumerate(tiers)))
        skill(kit, "stacks", "tool")
        agents = AgentRegistry(kit)
        self.assertEqual({a.id for a in agents.list_all()}, {f"role{i}" for i in range(4)})
        self.assertTrue(all(a.is_ready for a in agents.list_all()))

    def test_agents_validate_exit_status(self):
        kit = self.prepare_cli()
        registry = kit / "configs/agents/agents.toml"
        skill(kit, "stacks", "tool")
        write(registry, '[agents.ready]\nskills = ["tool"]\n')
        self.assertIn("Missing Dependencies : 0", run(kit, "agents", "validate"))
        for config, message in (
            ('[agents.ready]\nskills = ["tool"]\n[agents.broken]\nskills = ["absent"]', "missing skills"),
            ("[agents]", "No agent profiles"),
            ("[agents.broken", "Cannot load agent registry"),
            ('[agents.broken]\nskills = ""', "Cannot load agent registry"),
            (None, "No agent profiles"),
        ):
            with self.subTest(config=config):
                if config is None:
                    registry.unlink()
                else:
                    write(registry, config)
                result = subprocess.run([str(kit / "bin/agents-kit"), "agents", "validate"],
                                        cwd=kit, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stdout + result.stderr)

    def test_mcp_doctor_exit_status_tracks_portability(self):
        kit = self.prepare_cli()
        for portable, path in ((True, "relative/path"), (False, "/home/example/path")):
            write(kit / "configs/mcp/servers.json", json.dumps({"demo": {"command": "python3", "args": [path]}}))
            for options in ([], ["--json"]):
                with self.subTest(portable=portable, options=options):
                    result = subprocess.run([str(kit / "bin/agents-kit"), "mcp", "doctor", *options],
                                            cwd=kit, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0 if portable else 1, result.stderr)
                    if options:
                        self.assertIs(json.loads(result.stdout)["portability_ok"], portable)
                    else:
                        self.assertEqual("Hardcoded machine path" in result.stdout, not portable)

    def test_cli_test_discovers_from_outside_checkout(self):
        kit = self.prepare_cli()
        write(kit / "tests/test_import.py",
              "import unittest\nfrom core import paths\n"
              "class TestImport(unittest.TestCase):\n    def test_import(self):\n        self.assertTrue(paths)\n")
        result = subprocess.run([str(kit / "bin/agents-kit"), "test"], cwd=self.tmp_path,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 1 test", result.stderr)

    def test_quarantine_modes_and_nested_skills(self):
        kit = self.prepare_cli()
        verified = skill(kit, "planning-grilling", "spec-forge", 45, "Database tooling " * 18)
        nested = write(verified / "skills/child/SKILL.md", "short")
        stub = skill(kit, "stacks", "stub", 44)
        archived = skill(kit, "_incubator/old", "history", 90)
        index = paths.resolve_router_index_json(kit)
        dry = run(kit, "quarantine-stubs", "--dry-run")
        self.assertIn("Would move skills/stacks/stub", dry)
        self.assertNotIn("child", dry)
        self.assertTrue(stub.is_dir())
        self.assertFalse(index.exists())
        custom = kit / "preview/index.json"
        run(kit, "quarantine-stubs", "--dry-run", "--output", str(custom))
        self.assertTrue(custom.is_file())
        self.assertFalse(index.exists())
        self.assertTrue(stub.is_dir())

        subprocess.run([sys.executable, "-S", "tools/quarantine_stubs.py", "--kit-dir", str(kit),
                        "--index-only"], cwd=kit, capture_output=True, check=True)
        self.assertTrue(stub.is_dir())
        self.assertTrue(archived.is_dir())
        data = json.loads(index.read_text())
        self.assertEqual(data, json.loads(custom.read_text()))
        self.assertEqual(data["version"], "5.0.0")
        self.assertEqual(data["min_verified_lines"], 45)
        self.assertEqual(data["incubator_count"], 2)
        self.assertEqual(data["verified_count"], 1)
        row, = data["skills"]
        self.assertEqual(row["tier"], "verified")
        self.assertEqual(row["line_count"], 45)
        self.assertEqual(row["path"], "skills/planning-grilling/spec-forge/SKILL.md")
        self.assertTrue(0 < len(row["summary"]) <= 160)
        self.assertNotIn("\n", row["summary"])
        self.assertLessEqual({"api", "oauth", "database", "spec", "forge", "planning-grilling"}, set(row["keywords"]))
        self.assertEqual(len(row["keywords"]), len(set(row["keywords"])))
        self.assertLessEqual(len(row["keywords"]), 16)
        self.assertTrue(all(term == term.lower() for term in row["keywords"]))

        dst = kit / "skills/_incubator/stacks/stub"
        write(dst / "preserved.txt", "keep")
        write(dst / "SKILL.md", "previous")
        original = (stub / "SKILL.md").read_text()
        run(kit, "quarantine-stubs")
        self.assertFalse(stub.exists())
        self.assertEqual((dst / "SKILL.md").read_text(), original)
        self.assertEqual((dst / "preserved.txt").read_text(), "keep")
        self.assertTrue(nested.is_file())
        self.assertTrue(archived.is_dir())
        self.assertEqual(json.loads(index.read_text()), data)
        self.assertEqual(quarantine_stubs(kit)["moved"], [])
        self.assertEqual(quarantine_stubs(kit, min_lines=46, dry_run=True)["verified_count"], 0)

    def test_quarantine_moves_whole_package_and_rejects_symlink_target(self):
        kit = self.kit
        skill(kit, "stacks", "kept", 50)
        stub = skill(kit, "stacks", "short", 10)
        write(stub / "scripts/run.py", "# asset")
        quarantine_stubs(kit)
        self.assertTrue((kit / "skills/_incubator/stacks/short/scripts/run.py").is_file())
        synced = json.loads((kit / "catalog/skills.json").read_text())
        self.assertEqual([item["name"] for item in synced["skills"]], ["kept"])
        other = skill(kit, "stacks", "other", 15)
        (kit / "skills/_incubator/stacks/other").symlink_to(kit)
        with self.assertRaises(ValueError):
            quarantine_stubs(kit)
        self.assertTrue(other.is_dir())

    def test_seven_verified_packs_are_bounded_and_disjoint(self):
        kit = self.prepare_cli()
        out = self.tmp_path / "plugins"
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
        self.assertEqual(set(result["packs"]), set(categories))
        self.assertEqual({p.name for p in out.iterdir()}, set(categories))
        names = set()
        for pack, (_, expected) in categories.items():
            root = out / pack
            self.assertEqual(json.loads((root / "plugin.json").read_text())["name"], pack)
            self.assertFalse((root / "rules").exists())
            links = list((root / "skills").iterdir())
            self.assertTrue(1 <= len(links) <= 22)
            self.assertIn(expected, {link.name for link in links})
            for link in links:
                self.assertTrue(link.is_symlink())
                self.assertFalse(os.path.isabs(os.readlink(link)))
                self.assertTrue(paths.is_verified_skill(link.resolve()))
                self.assertNotIn(link.name, names)
                names.add(link.name)
        self.assertFalse(names.intersection(EXTERNAL_PLUGIN_DUPLICATES | {"short", "cold", "late-category"}))
        self.assertEqual(len(names), result["total_skills"])
        frontend = result["packs"]["agents-kit-frontend"]
        self.assertEqual(frontend["count"], 22)
        self.assertEqual(frontend["skills"][-1], "ui-11")
        copied = json.loads(run(
            kit, "build-packs", "--output-dir", str(out), "--max-per-pack", "1", "--copy", "--json"
        ))
        self.assertEqual(copied["total_skills"], 7)
        for pack in categories:
            entry, = (out / pack / "skills").iterdir()
            self.assertFalse(entry.is_symlink())
            self.assertTrue((entry / "SKILL.md").is_file())

    def test_native_adapter_and_planner_filter_and_limit(self):
        kit = self.kit
        skills = [skill(kit, "stacks", f"service-{i:02}") for i in range(30)]
        router = skill(kit, "ops-guardrails", "agents-kit-router")
        invalid = [skill(kit, "_incubator/stacks", "hidden", 70), skill(kit, "stacks", "short", 44)]
        adapter = AntigravityHostAdapter(kit, kit)
        adapter.generate_configs(invalid + skills[:2] + skills + [router])
        config = kit / ".agents/skills.json"
        entries = json.loads(config.read_text())["entries"]
        self.assertEqual(entries, [
            {"path": "skills/ops-guardrails", "include_only": ["agents-kit-router"]},
            {"path": "skills/stacks", "include_only": [s.name for s in skills[:24]]},
        ])
        self.assertFalse((kit / ".agents/skills").exists())
        self.assertEqual(inspect_project(kit, kit).active_skills, 25)
        adapter.generate_configs(skills + [router], max_skills=1)
        self.assertEqual(json.loads(config.read_text())["entries"], entries[:1])

        target = self.tmp_path / "target"
        planner = InstallationPlanner(kit, target, categories=["stacks", "_incubator", "ops-guardrails"])
        plan = planner.plan()
        planner.execute(plan, dry_run=True)
        self.assertFalse(target.exists())
        planner.execute(plan)
        config = target / ".agents/skills.json"
        mounted = json.loads(config.read_text())["entries"]
        self.assertTrue(all(Path(item["path"]).is_absolute() for item in mounted))
        self.assertEqual([e["include_only"] for e in mounted], [e["include_only"] for e in entries])
        self.assertTrue(inspect_project(target, kit).healthy)
        config.write_text('{"entries":[]}')
        planner = InstallationPlanner(kit, target, categories=["stacks"])
        self.assertTrue(planner.plan().has_conflicts)
        with self.assertRaises(RuntimeError):
            planner.execute(planner.plan())
        self.assertEqual(config.read_text(), '{"entries":[]}')

    def test_non_native_planner_excludes_stubs(self):
        kit = self.kit
        skill(kit, "stacks", "active")
        skill(kit, "stacks", "stub", 44)
        skill(kit, "_incubator/stacks", "hidden", 55)
        for host, folder in (("claude", ".claude"), ("codex", ".agents")):
            with self.subTest(host=host, folder=folder):
                target = self.tmp_path / host
                planner = InstallationPlanner(kit, target, host=host, categories=["stacks", "_incubator"])
                planner.execute(planner.plan())
                link, = (target / folder / "skills").iterdir()
                self.assertTrue(link.is_symlink())
                self.assertEqual(link.name, "active")
                manifest = ManifestManager(target).load_manifest()
                self.assertEqual(manifest.installed_skills, ["active"])
                self.assertEqual(uninstall_managed(target)["removed_skills"], 1)
                self.assertFalse(link.is_symlink())

    def test_all_155_active_skills_have_trigger_descriptions_and_zero_lint_issues(self):
        active = paths.iter_active_skill_mds(ROOT / "skills")
        catalog = json.loads((ROOT / "catalog/skills.json").read_text(encoding="utf-8"))
        self.assertEqual(len(active), 155)
        self.assertEqual(catalog["total_skills"], 155)
        self.assertCountEqual(
            (item["path"] for item in catalog["skills"]),
            (md.relative_to(ROOT).as_posix() for md in active),
        )

        descriptions = {skill.rel_path: skill.description for skill in SkillRegistry(ROOT).list_all()}
        triggers = ("use when", "use for", "use to", "triggers")
        for item in catalog["skills"]:
            with self.subTest(path=item["path"]):
                description = item["description"]
                self.assertEqual(description, descriptions[item["path"]])
                self.assertGreaterEqual(len(description.strip()), 80)
                self.assertLessEqual(len(description), 350)
                self.assertTrue(any(phrase in description.lower() for phrase in triggers))

        # lint_all_skills appends "skills" to the kit root and includes nested guides.
        report = lint_all_skills(ROOT)
        self.assertEqual(report["total_scanned"], 166)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["valid"], 166)

    def test_readme_documents_all_155_active_skills_and_valid_relative_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        markdown = re.sub(r"^ {0,3}```[^\n]*\n.*?^ {0,3}```[ \t]*$", "", readme, flags=re.M | re.S)
        # Match destinations independently so linked badges expose both URLs.
        targets = set(re.findall(r"\]\(([^)\n]+)\)", markdown))
        active = {md.relative_to(ROOT).as_posix() for md in paths.iter_active_skill_mds(ROOT / "skills")}
        self.assertEqual(len(active), 155)
        self.assertEqual(active - targets, set())
        for target in sorted(targets):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            with self.subTest(target=target):
                relative = Path(target.partition("#")[0])
                self.assertFalse(relative.is_absolute())
                self.assertTrue((ROOT / relative).resolve().is_relative_to(ROOT))
                self.assertTrue((ROOT / relative).exists())

        packs = build_packs(ROOT, output_dir=self.tmp_path / "packs")["packs"]
        by_slug = {slug: name for name, pack in packs.items() for slug in pack["skills"]}
        self.assertEqual(len(by_slug), 95)
        catalog = json.loads((ROOT / "catalog/skills.json").read_text(encoding="utf-8"))
        rows = set(markdown.splitlines())
        for item in catalog["skills"]:
            path = item["path"]
            pack = by_slug.get(Path(path).parent.name, "Catalog CLI")
            description = item["description"].replace("|", r"\|")
            row = f"| [`{item['name']}`]({path}) | `{pack}` | {description} |"
            self.assertTrue(row in rows, f"Missing or outdated README row for {path}")

    def test_pack_builder_descriptions_are_rich_and_non_placeholder(self):
        self.assertEqual(len(PACKS), 7)
        self.assertEqual(set(PACK_DESCRIPTIONS), set(PACKS))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for pack, description in PACK_DESCRIPTIONS.items():
            with self.subTest(pack=pack):
                self.assertIsInstance(description, str)
                self.assertGreaterEqual(len(description.strip()), 80)
                self.assertFalse(description.strip().startswith("Verified skills for "))
                self.assertIn(description, readme)

    def test_search_finds_every_active_skill_by_name(self):
        router = SkillRouter(ROOT)
        catalog = json.loads((ROOT / "catalog/skills.json").read_text(encoding="utf-8"))
        names = {s["name"] for s in catalog["skills"]}
        self.assertEqual(len(names), catalog["total_skills"])
        self.assertEqual(names, {s.name for s in router.registry.list_all()})
        for name in sorted(names):
            for query in (name, name.replace("-", " ")):
                with self.subTest(query=query):
                    result = router.recommend(query, top_k=15, min_score=1.0)
                    self.assertEqual([r.skill.name for r in result.recommendations[:1]], [name])
        for query, expected in (
            ("systematic-debugging", "systematic-debugging"),
            ("systematic debugging", "systematic-debugging"),
            ("external-content-sanitizer", "external-content-sanitizer"),
            ("content-sanitizer", "external-content-sanitizer"),
            ("react-hook", "react-hook-form-zod"),
            ("react", "react-hook-form-zod"),
        ):
            with self.subTest(query=query):
                self.assertIn(f"] {expected}\n", run(ROOT, "search", query))

    def test_plural_triggers_and_indexed_route(self):
        for term, plural in (("unit test", "unit tests"), ("pre-commit hook", "pre-commit hooks"),
                             ("security policy", "security policies"), ("search box", "search boxes")):
            with self.subTest(term=term):
                self.assertTrue(has_term(plural, term))
                self.assertFalse(has_term("x" + plural, term))
                self.assertFalse(has_term(plural + "uite", term))
        query = "Write unit tests"
        result = SkillRouter(ROOT).recommend(query)
        self.assertEqual(result.intent_analysis.primary_intent, "testing")
        self.assertEqual(result.recommendations[0].skill.name, "test-driven-development")
        self.assertIn("Trigger matched: 'unit test'", result.recommendations[0].reasons)
        self.assertIn("/test-driven-development/SKILL.md", run(ROOT, "route", query).splitlines()[0])

    def test_agent_router_distinguishes_typography_from_typos(self):
        router = AgentRouter(ROOT)
        for query, expected in (("Review typography in React", "frontend_architect"),
                                ("Review typos in React", "main_agent")):
            with self.subTest(query=query):
                routed = router.route_agent(query, extract_intents(query), [])
                self.assertEqual(routed.to_dict()["primary_agent"], expected)

    def test_route_fallback_and_indexed_cli(self):
        kit = self.prepare_cli()
        for i in range(100):
            skill(kit, "stacks", f"postgres-{i:02}", 45 + i, "Tune database queries")
        skill(kit, "stacks", "postgres", 44)
        skill(kit, "_incubator/stacks", "postgres-hidden", 200)
        skill(kit, "stacks", "other", 45, "Postgres tuning")
        index = paths.resolve_router_index_json(kit)
        start = time.perf_counter()
        fallback = route_skills(kit, "postgres")
        self.assertLess(time.perf_counter() - start, 0.25)
        self.assertEqual(json.loads(run(kit, "route", "postgres", "--json")), fallback)
        self.assertFalse(index.exists())
        quarantine_stubs(kit, index_only=True)
        self.assertEqual(fallback, route_skills(kit, "postgres"))
        self.assertEqual([r["name"] for r in fallback], [f"postgres-{i}" for i in range(99, 94, -1)])
        self.assertEqual(route_skills(kit, "nonexistent"), [])
        self.assertEqual(json.loads(run(kit, "route", "postgres", "--json", "--top", "2")), fallback[:2])
        timings = []
        for _ in range(5):
            start = time.perf_counter()
            lines = run(kit, "route", "postgres").splitlines()
            timings.append(time.perf_counter() - start)
            self.assertEqual(lines, [f"{r['path']}  {r['summary']}" for r in fallback])
        self.assertLess(statistics.median(timings), 0.25, timings)

    def test_export_catalog_default_skips_incubator(self):
        kit = self.prepare_cli()
        skill(kit, "stacks", "active")
        skill(kit, "_incubator/stacks", "hidden", 50)
        run(kit, "export-skills-json")
        data = json.loads((kit / "catalog/skills.json").read_text())
        self.assertEqual([item["name"] for item in data["skills"]], ["active"])
        self.assertFalse((kit / "skills.json").exists())

    def test_legacy_migration_removes_only_managed_kit_links(self):
        kit = self.kit
        target = self.tmp_path / "target"
        root = target / ".agents/skills"
        root.mkdir(parents=True)
        active = skill(kit, "stacks", "active")
        stub = skill(kit, "stacks", "stub", 10)
        user = skill(self.tmp_path / "user", "custom", "personal")
        for folder in (active, stub, user):
            (root / folder.name).symlink_to(folder)
        manager = ManifestManager(target)
        manager.save_manifest(preset="minimal", mode="symlink", categories=["stacks"],
                              installed_skills=["active", "stub"], managed_files={},
                              version="4.4.0", kit_dir=str(kit))
        planner = InstallationPlanner(kit, target, categories=["stacks"])
        planner.execute(planner.plan())
        self.assertEqual([link.name for link in root.iterdir()], ["personal"])
        self.assertEqual(manager.load_manifest().installed_skills, ["active"])
        self.assertTrue(manager.load_manifest().native_mount)
        self.assertTrue(inspect_project(target, kit).healthy)
        uninstall_managed(target)
        self.assertEqual((root / "personal").resolve(), user)
        self.assertTrue((active / "SKILL.md").exists())
        self.assertTrue((stub / "SKILL.md").exists())

    def test_link_to_incubator_cannot_reactivate_archived_skill(self):
        kit = self.kit
        archived = skill(kit, "_incubator/stacks", "archived", 80)
        category = kit / "skills/stacks"
        category.mkdir()
        alias = category / "alias"
        alias.symlink_to(archived)
        self.assertFalse(paths.is_verified_skill(alias))
        self.assertFalse(paths.iter_active_skill_mds(kit / "skills"))
        self.assertEqual(SkillRegistry(kit).get_total_count(), 0)
        self.assertFalse(route_skills(kit, "archived"))
        self.assertEqual(build_packs(kit)["total_skills"], 0)

    def test_doctor_rejects_invalid_native_mounts(self):
        entries = [
            {"path": "absent", "include_only": ["gone"]},
            {"path": ".", "include_only": ["../other"]},
            {"path": ".", "include_only": "wrong type"},
        ]
        for i, entry in enumerate(entries):
            with self.subTest(entry=entry):
                project = self.tmp_path / f"project-{i}"
                write(project / ".agents/skills.json", json.dumps({"entries": [entry]}))
                health = inspect_project(project, self.kit)
                self.assertFalse(health.healthy)
                self.assertTrue(health.invalid_paths)
                self.assertIn("antigravity", health.detected_hosts)

    def test_web_catalog_export_and_header_contract(self):
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "tools/export_web_catalog.py", "--check"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        header = (ROOT / "web/src/components/ResearchAgentHeaderFootnote.tsx").read_text(encoding="utf-8")
        self.assertIn("from 'gsap'", header)
        self.assertIn("from 'three'", header)
        self.assertIn("EffectComposer", header)
        app = (ROOT / "web/src/App.tsx").read_text(encoding="utf-8")
        self.assertIn("<ResearchAgentHeaderFootnote />", app)

