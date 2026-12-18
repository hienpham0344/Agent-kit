# IDE and host compatibility · v5.0

The Anti-Token Hybrid Architecture keeps shared sources in `configs/rules/`, `configs/agents/`, `configs/workflows/` and `configs/mcp/`. The table describes intended installation artifacts. Confirm runtime support in the selected host and version.

| Host | Expected files or mounts | Smoke check |
| --- | --- | --- |
| Antigravity | `.agents/skills.json`, `.agents/agents.toml`, `AGENTS.md` or native `packs/agents-kit-*` | Resolve an allowed guide and run a read-only `research` scout on `flash_lite` |
| Claude Code | `CLAUDE.md`, `.claude/skills/`, plugin source in `configs/claude-plugin/` | Open an installed guide by slug |
| Codex | `AGENTS.md`, `.agents/skills/`, project registry | Verify instructions and a read-only file citation |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/agents/*.agent.md` | Select one of the 22 host profiles and inspect its tools |
| Cursor | `.cursorrules` | Confirm the project rules apply to a small edit |
| Windsurf | `.windsurfrules` | Confirm the generated rules are in scope |

## Discovery checks

For Antigravity, cap `include_only` at 25 verified skills across entries. Native packs contain `plugin.json` and up to 22 one-level `skills/<skill>/SKILL.md` entries each. Verify there is no duplicate rules file in a pack. Use `agents-kit route "<task>"` to choose one or two additional guides on demand.

Preview the selected `--host` and inspect its installed files before running `agents-kit doctor --project /path/to/project --json`. Check MCP tool availability independently of configuration presence. Antigravity `run_workflow`, browser access and the external Codex launchers each require a working runtime. See [host adapters](../architecture/host-adapters.md) and [orchestration](../architecture/orchestration.md).
