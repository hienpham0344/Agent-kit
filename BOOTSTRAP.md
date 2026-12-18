# Bootstrap Agents-kit v5.0

Use Python 3.11+ and Git. Run setup from a trusted kit checkout. Keep the kit and the target project separate.

## 1. Locate the CLI

```bash
KIT="$HOME/.agents-kit"
if [ ! -x "$KIT/bin/agents-kit" ]; then
  git clone --depth 1 https://github.com/hienpham0344/Agent-kit.git "$KIT"
fi
"$KIT/bin/agents-kit" setup-env --symlink-bin
export PATH="$HOME/.local/bin:$PATH"
agents-kit --help
agents-kit doctor --json
```

Confirm kit health (`155` verified active skills, `0` missing/broken dependencies) before installing into target workspaces or mounting global packs.

## 2. Select the context budget

```bash
cd "$KIT"
agents-kit build-packs
agents-kit route "<task>"
# Optional: import new upstream SKILL.md bundles into the 0-token cold catalog
agents-kit import-github <owner/repo> --category <category>
```

For native Antigravity plugins, symlink `packs/agents-kit-core` (12 skills) and optionally `packs/agents-kit-frontend` (22 anti-slop UI + frontend skills) into `~/.gemini/config/plugins/`. Each pack has a one-level `skills/<skill>/SKILL.md` layout (`<= 22` verified skills) and omits duplicate `rules/AGENTS.md` files. For project-scoped discovery, use the generated `.agents/skills.json` allowlist below.

## 3. Preview and install

```bash
PROJECT=/absolute/path/to/project
agents-kit install "$PROJECT" --preset auto --host antigravity --backup --dry-run
```

Inspect conflicts and preserve local rules. Then run the reviewed plan and verify the target.

```bash
agents-kit install "$PROJECT" --preset auto --host antigravity --backup
agents-kit doctor --project "$PROJECT" --json
cd "$PROJECT"
python3 - <<'PY'
import json, pathlib, tomllib
p = pathlib.Path
entries = json.loads(p(".agents/skills.json").read_text())["entries"]
assert entries and all(e["path"] and e["include_only"] for e in entries)
assert sum(len(e["include_only"]) for e in entries) <= 25
assert tomllib.loads(p(".agents/agents.toml").read_text())["version"] == "3.0.0"
assert p("AGENTS.md").stat().st_size
PY
```

Confirm the project is managed and healthy. Use `agents-kit-router` to select one or two guides and `read_file` slices of at most 80 lines.

## 4. Optional global Antigravity sync

Compare `$KIT/configs/agents/antigravity-global-agents.toml` with `~/.gemini/config/agents.toml`. Preserve custom roles and check the required global skills and launchers. For a reviewed replacement on Linux, keep a numbered backup.

```bash
mkdir -p "$HOME/.gemini/config"
cp --backup=numbered "$KIT/configs/agents/antigravity-global-agents.toml" "$HOME/.gemini/config/agents.toml"
```

Reload the host and verify the ten global roles. The project registry also includes six specialist blueprints.
