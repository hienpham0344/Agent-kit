# Host adapters and startup context

The v5.0 adapter contract separates kit sources under `configs/` from files installed into a project. Preview with `agents-kit install /path/to/project --preset auto --host antigravity --backup --dry-run`. Check conflicts and the selected host before writing.

## AntigravityHostAdapter

Stack detection and the preset select up to 25 verified skills across all entries in `.agents/skills.json`. Each `path` points to a skill root. Each `include_only` lists the allowed child directories.

```json
{"entries":[{"path":"/opt/agents-kit/skills/engineering-core","include_only":["systematic-debugging"]}]}
```

Check that each allowed child resolves to a readable `SKILL.md`, names are unique, and paths exclude `skills/_incubator/`. Verify `AGENTS.md` from `configs/rules/AGENTS.md` and `.agents/agents.toml` from `configs/agents/agents.toml`. A registry must be loaded by the host before its roles can run.

For native discovery use `bin/agents-kit build-packs`. Each one-level `packs/agents-kit-*` plugin has a `plugin.json` and up to 22 verified `skills/<skill>/SKILL.md` entries. Keep the project rules outside the plugins. Start with `agents-kit-core` and select the domain packs the project needs. Avoid redundant mounts.

During migration, an adapter that creates the old Antigravity `.agents/skills/` symlink tree or reads root-level `rules/` and `agents/` still needs the v5.0 path update. Check generated artifacts before reporting installation success.

## Other host outputs

| Selector | Source or behavior | Target |
| --- | --- | --- |
| `claude` | Project instructions and selected skills, with plugin metadata under `configs/claude-plugin/` | `CLAUDE.md`, `.claude/skills/` |
| `codex` | Rules, registry and skills | `AGENTS.md`, `.agents/agents.toml`, `.agents/skills/` |
| `copilot` | `configs/rules/copilot-instructions.md` and `configs/agents/profiles/` | `.github/copilot-instructions.md`, `.github/agents/` |
| `cursor` | `configs/workflows/templates/CURSORRULES-TEMPLATE.md` | `.cursorrules` |
| `windsurf` | Same rules template | `.windsurfrules` |

Check `configs/mcp/` separately for tool configuration. Run `agents-kit doctor --project /path/to/project --json`, then test one skill lookup and a read-only action in the actual host. See [IDE compatibility](../compatibility/IDE-COMPATIBILITY.md).
