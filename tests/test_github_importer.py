"""Unit tests for tools/github_importer.py and `agents-kit import-github`."""

import tempfile
import unittest
from pathlib import Path

from tools.github_importer import discover_repo_skills, import_github_skills


def _make_skill(root: Path, rel_dir: str, name: str, desc: str, body_lines: int = 55) -> Path:
    skill_dir = root / rel_dir
    skill_dir.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"- Rule line {idx}" for idx in range(body_lines))
    (skill_dir / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{body}\n",
        encoding="utf-8",
    )
    return skill_dir


class TestGithubImporter(unittest.TestCase):
    def setUp(self):
        self.tmp_path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_discover_repo_skills_deduplicates_multi_host_mirrors(self):
        repo = self.tmp_path / "upstream"
        _make_skill(repo, "plugin/skills/impeccable", "impeccable", "Canonical plugin skill.")
        _make_skill(repo, ".cursor/skills/impeccable", "impeccable", "Cursor mirror copy.")
        _make_skill(repo, ".claude/skills/impeccable", "impeccable", "Claude mirror copy.")
        _make_skill(repo, "tests/fixtures/fake", "fake", "Test fixture copy.")

        found = discover_repo_skills(repo)
        self.assertEqual(len(found), 1)
        canonical_name, folder_name, md_path = found[0]
        self.assertEqual(canonical_name, "impeccable")
        self.assertEqual(folder_name, "impeccable")
        self.assertEqual(md_path.parent.relative_to(repo), Path("plugin/skills/impeccable"))

    def test_import_github_skills_trims_long_desc_skips_stubs_and_copies_license(self):
        repo = self.tmp_path / "upstream"
        repo.mkdir()
        (repo / "LICENSE").write_text("MIT License\n", encoding="utf-8")

        long_desc = (
            "Official performance rules from Vercel Engineering for React and Next.js apps. "
            + ("Extra verbose trigger sentence that bloats active prompt tokens. " * 8)
        )
        s_dir = _make_skill(repo, "skills/react-perf", "vercel-react-perf", long_desc, body_lines=60)
        (s_dir / "rules").mkdir()
        (s_dir / "rules" / "async-waterfalls.md").write_text("# Async Waterfalls\n", encoding="utf-8")
        _make_skill(repo, "skills/tiny-stub", "tiny-stub", "Too short stub.", body_lines=5)

        kit = self.tmp_path / "kit"
        (kit / "skills" / "frontend-mastery").mkdir(parents=True)
        (kit / "catalog").mkdir(parents=True)

        report = import_github_skills(
            str(repo),
            "frontend-mastery",
            kit_dir=kit,
            upstream_label="vercel-labs/agent-skills",
            sync_catalog=False,
        )
        self.assertEqual(report["imported"], ["vercel-react-perf"])
        self.assertTrue(any("stub" in item["reason"] for item in report["skipped"]))

        imported_dir = kit / "skills" / "frontend-mastery" / "vercel-react-perf"
        self.assertTrue((imported_dir / "LICENSE").is_file())
        self.assertTrue((imported_dir / ".upstream.json").is_file())
        self.assertTrue((imported_dir / "rules" / "async-waterfalls.md").is_file())
        content = (imported_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: vercel-react-perf", content)
        self.assertLessEqual(len(content.splitlines()[2]), 345)
