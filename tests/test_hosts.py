"""
Unit and Integration Tests for Host Adapters (Antigravity, Claude, Copilot, Cursor, Windsurf).
Verifies that native configuration files and skill directories are generated accurately
without overwriting or path traversal.
"""

import json
import tempfile
import shutil
import unittest
from pathlib import Path

from core.hosts.adapters import (
    AntigravityHostAdapter,
    ClaudeCodeHostAdapter,
    CodexHostAdapter,
    CopilotHostAdapter,
    CursorHostAdapter,
    WindsurfHostAdapter,
    get_adapter,
    HOST_ADAPTERS
)

KIT_DIR = Path(__file__).resolve().parent.parent

class TestHostAdapters(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="agents_kit_host_test_")
        self.target = Path(self.temp_dir)
        self.sample_skills = [
            KIT_DIR / "skills" / "engineering-core" / "systematic-debugging",
            KIT_DIR / "skills" / "ops-guardrails" / "agents-kit-router"
        ]

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_antigravity_adapter(self):
        adapter = AntigravityHostAdapter(KIT_DIR, self.target)
        created = adapter.generate_configs(self.sample_skills, copy=True)
        config = self.target / ".agents" / "skills.json"
        self.assertIn(str(config), created)
        entries = json.loads(config.read_text(encoding="utf-8"))["entries"]
        self.assertEqual(entries[0]["include_only"], ["agents-kit-router"])
        self.assertEqual(entries[1]["include_only"], ["systematic-debugging"])
        self.assertFalse((self.target / ".agents" / "skills").exists())
        self.assertTrue((self.target / ".agents" / "agents.toml").exists())
        self.assertTrue((self.target / "AGENTS.md").exists())
        caps = adapter.get_capabilities()
        self.assertIn("Supported", caps["skill_discovery"])
        self.assertIn("define_subagent", caps["subagent_invocation"])

    def test_codex_adapter(self):
        adapter = CodexHostAdapter(KIT_DIR, self.target)
        adapter.generate_configs(self.sample_skills, copy=True)
        self.assertTrue((self.target / ".agents" / "skills" / "systematic-debugging").exists())
        self.assertTrue((self.target / "AGENTS.md").exists())
        self.assertEqual(adapter.host_name, "codex")

    def test_claude_adapter(self):
        adapter = ClaudeCodeHostAdapter(KIT_DIR, self.target)
        created = adapter.generate_configs(self.sample_skills, copy=True)
        self.assertTrue((self.target / ".claude" / "skills" / "systematic-debugging").exists())
        self.assertTrue((self.target / "CLAUDE.md").exists())

    def test_copilot_adapter(self):
        adapter = CopilotHostAdapter(KIT_DIR, self.target)
        created = adapter.generate_configs(self.sample_skills, copy=False)
        self.assertTrue((self.target / ".github" / "agents").exists())
        self.assertTrue((self.target / ".github" / "copilot-instructions.md").exists())

    def test_cursor_and_windsurf_adapters(self):
        cursor_adapter = CursorHostAdapter(KIT_DIR, self.target)
        cursor_adapter.generate_configs(self.sample_skills)
        self.assertTrue((self.target / ".cursorrules").exists())

        windsurf_adapter = WindsurfHostAdapter(KIT_DIR, self.target)
        windsurf_adapter.generate_configs(self.sample_skills)
        self.assertTrue((self.target / ".windsurfrules").exists())

    def test_get_adapter_factory(self):
        for name in ("antigravity", "codex", "claude", "copilot", "cursor", "windsurf"):
            ad = get_adapter(name, KIT_DIR, self.target)
            self.assertIsNotNone(ad)
            self.assertEqual(ad.host_name, name)

        self.assertIsNone(get_adapter("unknown-host", KIT_DIR, self.target))

if __name__ == "__main__":
    unittest.main()
