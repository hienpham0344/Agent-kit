# Agents-kit v5.0 · Anti-Token Hybrid Architecture

Agents-kit gives coding assistants a small set of project rules, a searchable skill catalog and a way to delegate work with explicit file ownership. Gemini coordinates the task and verifies the result. Codex handles focused investigation, implementation and review. Each host loads only the context needed for the current task.

[Bootstrap](BOOTSTRAP.md) · [Skill routing](docs/architecture/skill-routing.md) · [Agent routing](docs/architecture/agent-routing.md) · [Host compatibility](docs/compatibility/IDE-COMPATIBILITY.md)

> **v5.0 Inventory** — **155 verified production skills** (plus 184 isolated `_incubator/` drafts at zero startup token cost), **7 one-level Antigravity packs** (`<= 22` skills each, zero duplicate rules), **16 Dual-Brain v3.0 subagent roles** (+ 22 Copilot profiles), **12 lean SDLC recipes**, **3 executable `run_workflow` pipelines**, and `<50 ms` local skill routing.

## How a request reaches a worker

```mermaid
flowchart TD
    Task["Task and project stack"] --> Gemini["Gemini · Thin Coordinator"]
    Mount["Native pack or workspace allowlist"] --> Gemini
    Gemini --> Router["agents-kit-router"]
    Index["catalog/router-index.json + skills.json"] --> Router
    Router --> Pick["Top five results · open one or two guides"]
    Pick --> Decision{"Who owns this step?"}
    Decision --> UI["Gemini · UI, browser, quick research"]
    Decision --> Dispatch["codex-dispatch · scoped worktree for writes"]
    Decision --> Specialist["Domain blueprint · focused advice"]
    Dispatch --> Review["Independent review for sensitive or large diffs"]
    UI --> Gate["Gemini · verify scope, diff and checks"]
    Review --> Gate
    Specialist --> Gate
    Gate --> Land["Apply verified changes"]
```

The startup budget covers a small allowlist or one-level plugins. A query reads index metadata. A worker gets the goal, relevant file anchors and a verification command. The coordinator checks the resulting diff and reruns a check independently.

## Quickstart

Use Python 3.11+ and Git. From a trusted checkout, register the CLI and check the installed version's command list. Use a separate application directory as the installation target.

```bash
git clone https://github.com/hienpham0344/Agent-kit.git "$HOME/.agents-kit"
cd "$HOME/.agents-kit"
bin/agents-kit setup-env --symlink-bin
export PATH="$HOME/.local/bin:$PATH"
agents-kit --help
agents-kit doctor --json
```

On a v5.0 checkout, build modular plugin bundles, query the 0-token index, or import open-source GitHub skill repositories directly into the cold catalog:

```bash
bin/agents-kit build-packs
bin/agents-kit route "diagnose a stale React state update"
bin/agents-kit import-github vercel-labs/agent-skills --category frontend-mastery --skills vercel-react-best-practices
```

For a managed workspace, preview all file operations first. Review conflicts, confirm the target path and retain backups before applying the plan.

```bash
PROJECT=/absolute/path/to/application
agents-kit install "$PROJECT" --preset auto --host antigravity --dry-run --backup
agents-kit install "$PROJECT" --preset auto --host antigravity --backup
agents-kit doctor --project "$PROJECT" --json
```

Check `AGENTS.md`, `.agents/agents.toml` and `.agents/skills.json` at the target. Verify the selected skills resolve, the registry loads and doctor reports a healthy managed project. See [BOOTSTRAP.md](BOOTSTRAP.md) for executable checks and optional global role sync.

## Context budgets and modular domain packs

The historical development workspace exposed 277 skill symlinks under `.agents/skills/`. The v5.0 packaging contract replaces that startup inventory and large root manifests with two discovery options.

- **Workspace allowlist** — `AntigravityHostAdapter` writes `.agents/skills.json`. Across all `entries`, `include_only` selects at most 25 verified skills matched to the detected stack. Keep the project rules and registry alongside the manifest.
- **Native plugins** — `agents-kit build-packs` assembles seven one-level bundles under `packs/agents-kit-*`. Each includes `packs/<pack>/plugin.json` and `packs/<pack>/skills/<skill>/SKILL.md`, with at most 22 verified skills per pack. Keep `AGENTS.md` at project level. Avoid duplicate mounts across packs and the workspace.

A workspace entry names a skill root and the slugs visible from it. Replace the sample root with a real installation path.

```json
{
  "entries": [
    {
      "path": "/opt/agents-kit/skills/engineering-core",
      "include_only": ["systematic-debugging", "webapp-testing"]
    }
  ]
}
```

| Native pack | Skills | Use it for |
| --- | :---: | --- |
| `agents-kit-core` | 12 | Baseline routing (`agents-kit-router`), token hygiene, architecture, debugging, security and CI/CD |
| `agents-kit-frontend` | 22 | Anti-AI-slop visual craft (`impeccable`, `frontend-design`, `better-*`), Tailwind v4 OKLCH tokens, SaaS dashboards, Next.js 15/16, React 19 and Vercel rules |
| `agents-kit-backend` | 22 | FastAPI, Hono/Bun, tRPC v11, Drizzle ORM, NestJS, Go, Rust Axum, Stripe webhooks, Python `uv`/Ruff and domain architecture |
| `agents-kit-ai-mcp` | 10 | Vercel AI SDK, OpenAI Responses/Agents SDK, LangGraph, MCP Streamable HTTP + OAuth 2.1 and prompt caching |
| `agents-kit-cloud-sre` | 14 | Docker, Kubernetes, CI/CD, Vercel optimization/deployment, Git workflows and observability |
| `agents-kit-security` | 7 | STRIDE threat modeling, attack trees, OWASP hardening, SAST and untrusted content sanitization |
| `agents-kit-docs-data` | 8 | Technical specs, developer guides, document pipelines and scientific/analytics workflows |

Start with `agents-kit-core` (plus `agents-kit-frontend` for web/UI work). Use `agents-kit route` to pull any of the remaining verified guides on demand without expanding the ambient prompt.

### Zero-conflict Anti-Slop UI routing

`agents-kit-frontend` integrates upstream craft libraries (`pbakaus/impeccable`, `jakubkrehel/skills`, `vercel-labs/agent-skills` and `anthropics/skills/frontend-design`) under a strict **Surface-Mode Routing** contract so editorial landing-page rules never collide with dense SaaS dashboards:

- **Persuade / Experience (Landing pages, marketing, portfolios)** — Pair `frontend-design` or `design-taste-frontend` with `impeccable` (*Persuade* mode); ban generic `Inter` + purple/blue gradient 3-card SaaS clichés.
- **Operate / Read (SaaS apps, dashboards, admin grids, docs)** — Use `impeccable` (*Operate* mode), `dashboard-tables-charts-architecture`, `shadcn-tailwind-v4-design-tokens` (`@theme` OKLCH) and `better-ui`/`better-typography`/`better-colors`; never apply anti-card landing-page rules or legacy Tailwind v3 generators.
- **Polish & Live QA** — Preserve incumbent `DESIGN.md` tokens (`better-layout`, `better-motion`, `better-accessibility`, `interface-review`, `viewport-audit`) and verify in a real browser (`browser` subagent on `flash`).

## Skill categories and on-demand routing

The source tree under `skills/<category>/<skill>/SKILL.md` groups engineering practice, architecture, UI and mobile, backend stacks, systems, AI, data, operations, security and documentation. `catalog/skills.json` is the machine-readable inventory. `catalog/router-index.json` is the compact lookup index.

1. Ask `agents-kit-router` to run `agents-kit route "<query>"`. Use a concrete symptom, stack and desired outcome.
2. The v5.0 router targets **<50 ms** for a local index lookup and returns up to five verified paths with one-line summaries. Measure latency on the deployed catalog. This is a performance target.
3. Use `read_file` with `StartLine` and `EndLine` to open one or two matching guides, at most 80 lines at a time. Follow references only when the task needs them.
4. If results are ambiguous, refine the query with an entry point, error or acceptance test. Keep unrelated skill bodies out of the prompt.

`tools/quarantine_stubs.py` (`agents-kit quarantine-stubs`) moves guides shorter than 45 lines to `skills/_incubator/<category>/<skill>/` and refreshes `catalog/router-index.json` + `catalog/skills.json`. `tools/github_importer.py` (`agents-kit import-github <owner/repo> --category <cat>`) imports open-source GitHub `SKILL.md` bundles directly into the cold catalog—deduplicating `.cursor`/`.claude`/`tests` mirrors, trimming descriptions over 340 characters, preserving upstream `LICENSE` + `.upstream.json` attribution, and failing closed on `tools/skill_linter.py` errors.

## Dual-Brain subagents

[configs/agents/agents.toml](configs/agents/agents.toml) v3.0.0 defines 16 roles under `[agents.<id>]`. The tier tables describe execution, invocation and token budgets. The 22 [Copilot profiles](configs/agents/profiles/) are separate host assets.

| Tier | Roles | Execution |
| --- | --- | --- |
| `gemini_native_roles` | `frontend_architect`, `ui_visual_critic`, `a11y_ux_auditor`, `browser_qa_runner`, `fast_doc_scout` | Register a role via `define_subagent` or use built-in `browser` on `flash` and `research` on `flash_lite` |
| `codex_offload_profiles` | `deep_recon_tracer`, `architecture_challenger`, `backend_implementer`, `hard_debugger`, `appsec_diff_reviewer` | `codex-dispatch` with `gpt-6.3-astra`, `ultra` effort and a 272k context profile |
| `specialist_blueprints` | `database_architect`, `devops_engineer`, `qa_automation_engineer`, `performance_engineer`, `technical_writer`, `security_auditor` | Load one domain brief when it can own an independent check |

Gemini retains UI, visual and CSS decisions, trivial single-file edits of at most 15 lines and the final verification gate. Use read-only `recon` for call chains and `think` for plan critique. Give `impl` or `hard` a clean HEAD, explicit `--worktree --scope` isolation and a maximum of two rounds. Check the launcher help. Some versions enable worktrees automatically for writes and accept only `--scope` as an explicit isolation argument.

For diffs over 80 lines or changes involving security, auth, databases or concurrency, run `codex-review` or `codex-dispatch --role review`. Inspect actual changed files including untracked files, reject any `SCOPE_VIOLATION` and run an independent test before applying a patch. Codex never commits or pushes.

The [global registry](configs/agents/antigravity-global-agents.toml) contains the ten Gemini and Codex roles with global skill names. Review it against `~/.gemini/config/CODEX_ORCHESTRATION.md` and the installed global skills before syncing to `~/.gemini/config/agents.toml`.

## Workflows

### Twelve recipes

Browse [configs/workflows/recipes/](configs/workflows/recipes/) for triggers, skill queries, steps and verification commands. Adapt example paths and test runners to the target repository.

| Delivery need | Recipes |
| --- | --- |
| Routine engineering | 01 feature development, 02 diagnosis and bugfix, 03 deep-module refactoring |
| Change control | 04 online database migration, 05 Git collaboration and release |
| Delegation | [06 Dual-Brain offload](configs/workflows/recipes/06-dual-brain-codex-offload-workflow.md), [07 parallel swarm](configs/workflows/recipes/07-parallel-swarm-delivery-workflow.md) |
| Domain checks | AI model evaluation, Terraform deployment, Expo release, gstack product launch and k6 load testing |

Use `/swarm` only after assigning disjoint file scopes and freezing shared contracts. Each author works in an isolated checkout. Intermediate handoffs go directly to `@verifier`. The coordinator merges verified SHAs only after the cross-branch overlap check and runs the full post-merge suite.

### Three executable pipelines

The [Python scripts](configs/workflows/pipelines/) expose `async def run_pipeline(...)` for Antigravity `run_workflow`. A script can also describe its arguments, phases and JSON schemas or run an offline self-check.

| Script | Inputs | Gate |
| --- | --- | --- |
| `parallel_codebase_audit.py` | `target_paths`, `max_findings` | Three read-only angles, deduplicated by location and issue in severity order |
| `staged_feature_pipeline.py` | `feature_goal`, `fe_scope`, `be_scope`, `verify_cmd` | Frozen contract, disjoint file ownership, two implementation tracks and persistent verification |
| `skill_catalog_qa.py` | `skill_dirs`, `min_lines`, `check_git_diff` | Local metadata, depth and link checks followed by batched qualitative review |

```bash
python3 configs/workflows/pipelines/staged_feature_pipeline.py --describe
for script in configs/workflows/pipelines/*.py; do
  python3 "$script" --validate || exit 1
done
```

Offline validation checks script behavior without a live host. Catalog validation also reports local findings. Only a workflow run returns the combined agent verdict. In Antigravity, append the awaited entry point to the script text.

```python
run_workflow(
    Script=open("configs/workflows/pipelines/parallel_codebase_audit.py").read()
    + "\nawait run_pipeline(globals().get('args', {}))",
    Description="Review the API and its tests",
    Args={"target_paths": ["src/api", "tests"], "max_findings": 5},
)
```

The [templates](configs/workflows/templates/) contain 17 delivery templates plus the Cursor rules template. Use the spec, ADR, test fixtures and deployment examples selectively. The [context hook](configs/workflows/hooks/context-mode.json) is available for hosts with matching tooling.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `bin/`, `core/` | CLI, stack detection, planning, registries, routing and host adapters |
| `tools/` | `skill_linter.py`, `pack_builder.py`, `quarantine_stubs.py`, `github_importer.py` and token benchmarks |
| `skills/`, `skills/_incubator/` | Active source guides and isolated drafts |
| `catalog/`, `packs/` | Searchable metadata and generated native bundles |
| `configs/rules/` | Compact [AGENTS.md](configs/rules/AGENTS.md) and Copilot instructions |
| `configs/agents/` | Project and global registries plus host profiles |
| `configs/workflows/` | Recipes, executable pipelines, templates and hooks |
| `configs/mcp/`, `configs/claude-plugin/` | v5.0 MCP and Claude plugin configuration |
| `docs/`, `tests/` | Architecture, compatibility, benchmarks and automated checks |

## Multi-host compatibility

| Host selector | Project integration |
| --- | --- |
| `antigravity` | `.agents/skills.json`, `.agents/agents.toml` and `AGENTS.md`, plus optional native packs |
| `claude` | `CLAUDE.md` and `.claude/skills/` |
| `codex` | `AGENTS.md` and `.agents/skills/` for Codex discovery |
| `copilot` | `.github/copilot-instructions.md` and `.github/agents/*.agent.md` |
| `cursor` | `.cursorrules` from the rules template |
| `windsurf` | `.windsurfrules` from the rules template |

Select a host explicitly and inspect its dry run. Verify discovery and execution separately. The [adapter guide](docs/architecture/host-adapters.md) explains how to check generated files, and the [orchestration guide](docs/architecture/orchestration.md) covers worktree handoffs and landing checks.
