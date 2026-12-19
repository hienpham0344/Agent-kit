<div align="center">

# Agents-kit v5.0

**Anti-Token Hybrid Architecture**

Route coding tasks to one or two of 155 verified guides. Gemini coordinates and verifies the work. Codex handles scoped investigation, implementation and review.

[![Agents-kit CI](https://github.com/hienpham0344/Agent-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/hienpham0344/Agent-kit/actions/workflows/ci.yml)
[![Version v5.0.0](https://img.shields.io/badge/Version-v5.0.0-2563eb?style=flat-square)](pyproject.toml)
[![Python 3.11+ | 3.12](https://img.shields.io/badge/Python-3.11%2B%20%7C%203.12-3776ab?style=flat-square&logo=python&logoColor=white)](.github/workflows/ci.yml)
[![Zero runtime dependencies](https://img.shields.io/badge/Dependencies-Zero-087f5b?style=flat-square)](pyproject.toml)
[![License MIT](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](#license-and-attribution)

[![Skills 155 Active + 184 Incubator](https://img.shields.io/badge/Skills-155%20Active%20%2B%20184%20Incubator-6d28d9?style=flat-square)](#skill-catalog-and-on-demand-routing)
[![Estimated token savings 98.49%–99.99%](https://img.shields.io/badge/Token%20savings-98.49%25%E2%80%9399.99%25-087f5b?style=flat-square)](#token-estimates)
[![Routing speed 1.80 ms](https://img.shields.io/badge/Routing-1.80%20ms-0369a1?style=flat-square)](#routing-accuracy-and-latency)

[**Quickstart**](#quickstart-and-installation) · [**Packs**](#modular-domain-packs) · [**Roles**](#dual-brain-v30-subagents) · [**CLI**](#complete-cli-reference) · [**Benchmarks**](#benchmarks-and-ci) · [**Docs**](#documentation-map)

</div>

Try a read-only lookup from a checkout with Python 3.11+.

```bash
./bin/agents-kit route "React Hook Form Zod validation" --top 2
```

The first result points to [react-hook-form-zod](skills/frontend-mastery/react-hook-form-zod/SKILL.md). The CLI prints paths and summaries. You decide which guides to open.

## Table of contents

| Start here | Work with the kit | Look things up |
| --- | --- | --- |
| [Why Agents-kit v5.0?](#why-agents-kit-v50) | [UI craft and surface modes](#ui-craft-and-surface-modes) | [All 21 CLI commands](#complete-cli-reference) |
| [Architecture](#architecture) | [Catalog and routing](#skill-catalog-and-on-demand-routing) | [Six host adapters](#multi-host-compatibility) |
| [Install, update and uninstall](#quickstart-and-installation) | [Dual-Brain v3.0](#dual-brain-v30-subagents) | [Benchmarks and CI](#benchmarks-and-ci) |
| [Seven domain packs](#modular-domain-packs) | [Workflows and templates](#workflows-and-delivery-templates) | [Layout, docs and contributing](#repository-layout-and-contributing) |

## Why Agents-kit v5.0?

| Problem | Before | With v5.0 |
| --- | --- | --- |
| Startup discovery | The [legacy workspace](docs/architecture/BASELINE-AUDIT.md) exposed 277 skill symlinks. | Antigravity mounts up to 25 selected skills per workspace or up to 22 per native pack. |
| Prompt size | Loading every indexed guide for one debugging task costs an estimated 334,111 tokens. | The [same task](#token-estimates) with two recommended guides takes 5,051 tokens. A simulated filtered excerpt takes 47. |
| Ambient instructions | The old root rules occupied 6,166 bytes. | [Six governance sections](configs/rules/AGENTS.md) fit in 33 lines and 2,905 bytes, a 53% reduction under the 3.15 KB budget. |
| UI decisions | A landing-page ban on cards can strip useful grouping from an admin grid. | Choose the surface mode first, then pair a design guide with one targeted check. |
| Delegation | A worker can change shared files while another worker tests them. | Freeze the contract, isolate writes by path and have Gemini inspect the resulting diff independently. |
| Clean CI runners | A missing `pytest` or YAML package can stop collection or parsing. | The test suite uses `unittest`. The frontmatter parser has a standard-library fallback. |

## Architecture

### From request to verified change

Gemini coordinates the work. The [skill router](core/skill_index.py) finds relevant guidance. The [agent router](core/agent_router.py) considers intent, available roles and their skill dependencies. Running `route` alone never launches a worker.

```mermaid
flowchart TD
    Task["Task, stack and acceptance check"] --> Gemini["Gemini coordinator"]
    Gemini --> Route["agents-kit route · open one or two guides"]
    Route --> Owner{"Who owns this step?"}
    Owner --> UI["Gemini · UI, browser or small edit"]
    Owner --> Codex["codex-dispatch · isolated worktree and scope for writes"]
    Owner --> Expert["Specialist · one domain question"]
    UI --> Risk{"Sensitive diff or over 80 lines?"}
    Codex --> Risk
    Expert --> Risk
    Risk -->|Yes| Review["codex-review · independent two-pass gate"]
    Risk -->|No| Verify["Gemini · inspect scope and rerun a check"]
    Review --> Verify
    Verify -->|Pass| Land["Land reviewed changes and recheck"]
    Verify -->|Fail| Stop["Return findings or stop at the round limit"]
    classDef gate fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e
    class Gemini,Verify gate
```

A handoff includes the goal, permitted paths, relevant file locations and a command that can disprove success. Keep read-only investigations separate from implementation. Only the coordinator lands verified changes.

### Three layers of context

```mermaid
flowchart TD
    Rules["Layer 0 · Ambient rules (2,905 B)"]
    Rules --> Local["Layer 1 · Workspace allowlist (≤ 25 total)"]
    Rules --> Packs["Layer 1 · Seven native packs (≤ 22 each)"]
    Local --> Query["Search metadata on demand"]
    Packs --> Query
    Query --> Catalog["Layer 2 · Cold catalog (155 verified skills)"]
    Catalog --> Read["Read one or two matches (≤ 80 lines per slice)"]
    Query -.->|Skip| Drafts["Layer 2 · _incubator (184 drafts, 0 startup tokens)"]
    classDef cold fill:#f1f5f9,stroke:#64748b,color:#1e293b
    class Catalog,Drafts cold
```

**Layer 0** covers operating rules, typing and boundaries, routing and delegation, security and privacy, completion checks, and Git hygiene. **Layer 1** controls which skills the host discovers at startup. **Layer 2** keeps the full guide bodies on disk. The router can find an unmounted production guide without adding it to every future session.

## Quickstart and installation

Use **Python 3.11+** and **Git**. The CLI runs from the checkout with zero pip installs. [PyYAML ≥ 6.0](pyproject.toml) is optional. Host tools such as browser automation, Codex launchers and MCP servers have their own setup.

### 1. Install the global CLI

Keep the kit checkout separate from your application. `--symlink-bin` replaces any existing `~/.local/bin/agents-kit` entry, so inspect that path first.

```bash
KIT="$HOME/.agents-kit"
git clone https://github.com/hienpham0344/Agent-kit.git "$KIT"
"$KIT/bin/agents-kit" setup-env --symlink-bin
export PATH="$HOME/.local/bin:$PATH"
agents-kit doctor --project "$KIT" --json
```

Look for `"kit_healthy": true`. Without `--project`, `doctor` also checks the current directory and exits with status 1 if it is `UNINSTALLED`. Keep the checkout in place while the link is in use. If needed, add `~/.local/bin` to your shell's persistent `PATH`. Choose the managed workspace or native packs below for Antigravity discovery.

### 2. Install a managed workspace

Set `PROJECT` to an existing application root. Auto-detection chooses a preset from project files. Preview the operation counts and inspect any conflicts before applying.

```bash
PROJECT=/absolute/path/to/application
agents-kit install "$PROJECT" --preset auto --host antigravity --dry-run --backup
```

```bash
agents-kit install "$PROJECT" --preset auto --host antigravity --backup
agents-kit doctor --project "$PROJECT" --json
```

The [installation planner](core/planner.py) creates this layout for Antigravity.

```text
application/
├── AGENTS.md                       Project rules
├── .agents/
│   ├── agents.toml                 Project roles
│   ├── skills.json                 Filtered category mounts
│   ├── agents-kit.manifest.json    Host, preset, installed skills and file hashes
│   └── backups/install-*/          Replaced files when using --backup
└── docs/
    ├── workflows/                  SDLC recipes
    ├── templates/                  Planning and delivery files
    └── references/frontend/        Frontend guides
```

Look for `health.status` equal to `MANAGED` and `health.healthy` equal to `true` in the project report. Confirm that each selected directory resolves to a readable `SKILL.md` and that the host loads the registry. [BOOTSTRAP.md](BOOTSTRAP.md) includes executable checks.

### 3. Mount native Antigravity packs

Build the bundles in the kit checkout, then link only the plugins you want. This Linux example adds the core pack and leaves any existing destination intact.

```bash
cd "$KIT"
agents-kit build-packs
PLUGINS="$HOME/.gemini/config/plugins"
mkdir -p "$PLUGINS"
ln -sT "$KIT/packs/agents-kit-core" "$PLUGINS/agents-kit-core"
```

Reload Antigravity and check that `agents-kit-router` is discoverable. For a React app, also link `agents-kit-frontend`. For a Python service, pair core with `agents-kit-backend`. Keep `AGENTS.md` at project level and avoid mounting the same skill through both discovery paths.

### Update and uninstall safely

After updating the trusted checkout, run `build-packs` again for native bundles. For managed projects, `sync` reuses the recorded host, categories, preset and mode. Without a manifest it falls back to an automatic Antigravity install, so check `audit` first.

```bash
agents-kit audit "$PROJECT"
agents-kit sync "$PROJECT" --dry-run --backup
agents-kit sync "$PROJECT" --backup
agents-kit doctor --project "$PROJECT" --json
```

To remove a managed install, preview the counts with `agents-kit uninstall "$PROJECT" --dry-run`. Global CLI and plugin links are outside the project manifest.

> [!CAUTION]
> Back up local edits inside copied skill directories before running `agents-kit uninstall "$PROJECT"`. The [uninstaller](core/planner.py) checks managed config hashes but removes recorded skill directories as units.

## Modular domain packs

The [pack builder](tools/pack_builder.py) assigns **95 distinct skill directories** across **7 packs**. Each generated `packs/agents-kit-*/` has a `plugin.json` and one level of `skills/<slug>/SKILL.md`. The 22-skill ceiling applies to each pack. Combining packs increases the total visible to the host.

| Pack | Slots | Focus | Suggested pairing |
| --- | ---: | --- | --- |
| `agents-kit-core` | 12 | Routing, design, debugging, security and CI | Start here for a mixed repository |
| `agents-kit-frontend` | 22 | UI craft, React, Next.js, tokens and testing | Core + frontend for a web product |
| `agents-kit-backend` | 22 | APIs, typed services, persistence and billing | Backend + security for a payments API |
| `agents-kit-ai-mcp` | 10 | Tool calls, evaluation, retrieval and MCP | AI/MCP + backend for an agent service |
| `agents-kit-cloud-sre` | 14 | Deployment, observability, IaC and Git operations | Cloud/SRE + backend for an on-call team |
| `agents-kit-security` | 7 | Threat models, SAST and input handling | Security + cloud/SRE for infrastructure review |
| `agents-kit-docs-data` | 8 | Office documents, technical writing and data retrieval | Docs/data + AI/MCP for a research workflow |
| **Total** | **95** | **No repeated directory names** | Search the rest on demand |

### Workspace allowlist

For a narrower selection, use the [workspace schema](.agents/skills.json). Each `path` identifies a category root. Each `include_only` names child directories. Replace `/opt/agents-kit` with the checkout path on your machine. The [native installer](core/native.py) selects at most 25 unique names across all entries.

```json
{
  "entries": [
    {
      "path": "/opt/agents-kit/skills/ops-guardrails",
      "include_only": ["agents-kit-router", "token-optimization"]
    },
    {
      "path": "/opt/agents-kit/skills/stacks",
      "include_only": ["python-type-safety", "python-testing-patterns"]
    }
  ]
}
```

### Complete pack contents

Expand a pack to see its directory names in the default build. Directory names can differ from catalog display names.

<details>
<summary><strong>agents-kit-core</strong> · 12 skills</summary>

- `agents-kit-router` · `api-and-interface-design` · `authoring-technical-design`
- `ci-cd-and-automation` · `codebase-design` · `context-engineering-and-subagents`
- `database-design` · `debugging-strategies` · `error-handling-patterns`
- `git-conflict-resolution` · `security-and-hardening` · `token-optimization`

</details>

<details>
<summary><strong>agents-kit-frontend</strong> · 22 skills</summary>

- `better-accessibility` · `better-colors` · `better-interface`
- `better-layout` · `better-motion` · `better-typography`
- `better-ui` · `dashboard-tables-charts-architecture` · `frontend-design`
- `impeccable` · `interface-review` · `nextjs-app-router-deep-dive`
- `react-19-actions-hooks` · `react-hook-form-zod` · `shadcn-tailwind-v4-design-tokens`
- `tanstack-query-v5-caching` · `vercel-composition-patterns` · `vercel-react-best-practices`
- `viewport-audit` · `vitest-react-testing-library` · `web-design-guidelines`
- `zustand-state-management`

</details>

<details>
<summary><strong>agents-kit-backend</strong> · 22 skills</summary>

- `authoring-developer-guide` · `authoring-test-plan` · `avalanche-solidity-hardhat`
- `design-patterns` · `domain-modeling` · `drizzle-orm-postgres-performance`
- `fastapi-async-sqlalchemy2-production` · `go-clean-concurrency-services` · `hono-bun-edge-apis`
- `nestjs-modular-clean-architecture` · `project-document-discovery` · `pydantic-v2`
- `python-code-style` · `python-monorepo-architecture` · `python-project-structure`
- `python-testing-patterns` · `python-type-safety` · `python-uv-ruff-modern-tooling`
- `rust-axum-tokio-services` · `setup-ts-deep-modules` · `stripe-webhooks-idempotent-billing`
- `trpc-v11-typesafe-fullstack`

</details>

<details>
<summary><strong>agents-kit-ai-mcp</strong> · 10 skills</summary>

- `anthropic-prompt-caching-xml` · `function-calling-tool-use` · `langgraph-agent-workflows`
- `mcp-builder` · `mcp-streamable-http-oauth-security` · `openai-responses-agents-sdk`
- `rag-evaluation` · `token-optimization-tricks` · `vector-database-ops`
- `vercel-ai-sdk-streaming-agents`

</details>

<details>
<summary><strong>agents-kit-cloud-sre</strong> · 14 skills</summary>

- `browserbase-cloud-automation` · `cloud-and-production-deploy` · `cloudflare-workers-pages`
- `deploy-to-vercel` · `docker-and-containerization` · `git-advanced-workflows`
- `git-guardrails` · `github-pr-and-collaboration` · `neon-postgres-branching`
- `observability-and-instrumentation` · `terraform-modular-iac` · `triage`
- `vercel-cli-with-tokens` · `vercel-optimize`

</details>

<details>
<summary><strong>agents-kit-security</strong> · 7 skills</summary>

- `attack-tree-construction` · `external-content-sanitizer` · `sast-configuration`
- `security-requirement-extraction` · `smart-contract-security-evm` · `stride-analysis-patterns`
- `threat-mitigation-mapping`

</details>

<details>
<summary><strong>agents-kit-docs-data</strong> · 8 skills</summary>

- `docx` · `huggingface-hub-pipelines` · `nasa-earthdata-retrieval`
- `pdf` · `pptx` · `readme-crafting`
- `web-artifacts-builder` · `xlsx`

</details>

## UI craft and surface modes

**Zero-conflict anti-slop rule** — identify what the visitor needs to do on this surface before choosing a guide. A public pricing page and its billing console can share brand tokens while using different layouts. Give one guide the design decision and a second guide a specific check.

| Mode | Start with | Pair for one decision | Avoid |
| --- | --- | --- | --- |
| **Persuade / Experience** · landing pages, campaigns, portfolios | `impeccable` in Persuade or Experience mode | `frontend-design` for composition, type and a distinct visual direction | Defaulting to Inter, a purple-blue gradient and three interchangeable feature cards regardless of the brief |
| **Operate / Read** · dashboards, admin grids, docs | `impeccable` in Operate or Read mode | `dashboard-tables-charts-architecture` for density or `shadcn-tailwind-v4-design-tokens` for OKLCH and `@theme` | Applying a blanket anti-card rule to data groups, sacrificing scanability for spectacle or mixing Tailwind v3 generators with v4 tokens |
| **Polish & Live QA** · an existing surface | `interface-review` or `viewport-audit` | Select `better-layout`, `better-motion` or `better-accessibility` for the observed defect | Replacing an established identity or declaring a browser pass from source inspection |

Preserve the product brief and existing `DESIGN.md` tokens during refinement. Use `better-ui`, `better-typography` or `better-colors` for a focused second pass. Keep React performance and composition guidance separate from visual direction. For live QA, ask `browser_qa_runner` to exercise the actual page on `flash` and report viewport, selector, action and observed result.

**Frontend desk references** · [Tokens and palettes](references/frontend/design-tokens-and-color-palettes.md) · [Modern CSS](references/frontend/modern-css-cheat-sheet.md) · [React 19 and Next.js 15](references/frontend/react-19-and-nextjs15-reference.md) · [State management](references/frontend/state-management-matrix.md) · [TanStack Query v5](references/frontend/tanstack-query-v5-cookbook.md) · [WCAG audit](references/frontend/wcag-accessibility-audit-checklist.md)

**Upstream craft libraries** · [pbakaus/impeccable](https://github.com/pbakaus/impeccable) · [jakubkrehel/skills](https://github.com/jakubkrehel/skills) · [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) · [anthropics/skills](https://github.com/anthropics/skills)

## Skill catalog and on-demand routing

### How to read the counts

| Inventory | Count | What it measures |
| --- | ---: | --- |
| [Production catalog](catalog/skills.json) | **155** | Verified top-level `skills/<category>/<directory>/SKILL.md` records in 16 categories. The [router index](catalog/router-index.json) stores keywords, summaries and paths. |
| [Default linter scan](tools/skill_linter.py) | **166** | All 155 indexed files plus 11 nested guides under [spec-forge/skills/](skills/planning-grilling/spec-forge/skills/). They receive lint coverage without separate top-level entries. |
| [Incubator](skills/_incubator/) | **184** | Quarantined drafts excluded from default linting, packs and routing. **Zero startup tokens.** The default quarantine threshold is fewer than 45 lines. Of these drafts, 180 are below it and four longer UI guides remain isolated. |

Count by **path** when reconciling the inventories. Some [design-uiux](skills/design-uiux/) folders use aliases. For example, `image-to-code` lives in [image-to-code-skill](skills/design-uiux/image-to-code-skill/SKILL.md). The alias adds no extra file. The 95 pack slots are selections from the catalog.

### All 16 categories

| Category | Indexed | Representative skills |
| --- | ---: | --- |
| [`ai-llm`](skills/ai-llm/) | 9 | `function-calling-tool-use`, `rag-evaluation` |
| [`architecture-domain`](skills/architecture-domain/) | 10 | `api-and-interface-design`, `database-design` |
| [`cloud-infra`](skills/cloud-infra/) | 3 | `cloudflare-workers-pages`, `terraform-modular-iac` |
| [`data-ml-analytics`](skills/data-ml-analytics/) | 2 | `huggingface-hub-pipelines`, `nasa-earthdata-retrieval` |
| [`design-uiux`](skills/design-uiux/) | 29 | `impeccable`, `viewport-audit` |
| [`developer-productivity`](skills/developer-productivity/) | 1 | `google-workspace-automation` |
| [`documents-media`](skills/documents-media/) | 6 | `readme-crafting`, `xlsx` |
| [`engineering-core`](skills/engineering-core/) | 15 | `systematic-debugging`, `test-driven-development` |
| [`frontend-mastery`](skills/frontend-mastery/) | 22 | `react-hook-form-zod`, `vercel-react-best-practices` |
| [`mobile-crossplatform`](skills/mobile-crossplatform/) | 1 | `vercel-react-native-skills` |
| [`ops-guardrails`](skills/ops-guardrails/) | 15 | `agents-kit-router`, `token-optimization` |
| [`planning-grilling`](skills/planning-grilling/) | 11 | `spec-forge`, `writing-plans` |
| [`security-threat`](skills/security-threat/) | 8 | `stride-analysis-patterns`, `security-and-hardening` |
| [`stacks`](skills/stacks/) | 19 | `pydantic-v2`, `go-clean-concurrency-services` |
| [`testing-performance`](skills/testing-performance/) | 1 | `browserbase-cloud-automation` |
| [`web-advanced-graphics`](skills/web-advanced-graphics/) | 3 | `framer-motion-animation-patterns`, `tailwind-v4-performance` |
| **Total** | **155** | [Machine-readable inventory](catalog/skills.json) |

### Route one task

1. **State the failure and the stack.** Start with `agents-kit route "React Hook Form Zod validation" --top 2`. The default limit is five. Use `--json` for automation.
2. **Check the returned path and summary.** If the result is ambiguous, add the failing field, caller or acceptance test. Use `agents-kit recommend "validate a React checkout form" --project "$PROJECT" --explain` when project detection may change the ranking.
3. **Read only what applies.** Open one or two matching guides via `read_file`. Limit each slice to 80 lines, for example `StartLine=1` and `EndLine=80`. Follow an example or reference only when the current step needs it.
4. **Verify at the point of failure.** For a checkout form, reproduce the invalid submission, inspect the field error and rerun the relevant test. Use `agents-kit plan` if several owners need a handoff.

### Keep the catalog clean

- **Quarantine** — preview with `agents-kit quarantine-stubs --dry-run`. The normal [quarantine pass](tools/quarantine_stubs.py) moves top-level guides shorter than 45 lines into `skills/_incubator/<category>/<skill>/` and refreshes both JSON catalogs. `--index-only` rebuilds just the router index without moving directories.
- **Import** — [import-github](tools/github_importer.py) accepts a repository or local checkout, deduplicates mirrors such as `.cursor`, `.claude` and `tests`, and skips short guides by default. Descriptions over 340 characters are shortened to at most 320. It records `.upstream.json` and carries over an available upstream license such as `LICENSE`.
- **Validate** — the importer runs [skill_linter.py](tools/skill_linter.py) on each candidate and removes the rejected copy on errors. Review the skipped entries. Back up existing work before using `--force`, which replaces the destination before linting. For an application-only copy, use `add` instead of changing the central catalog.

## Dual-Brain v3.0 subagents

The [project registry](configs/agents/agents.toml) at version **3.0.0** defines **16 roles in three tiers**. The [global registry](configs/agents/antigravity-global-agents.toml) contains the first ten. The **22 [Copilot profiles](configs/agents/profiles/)** are separate Markdown assets. In the tables, `inherit` uses the host model and a dash means the registry leaves effort unset.

### `gemini_native_roles` · 5 roles

Register a scoped role with `define_subagent` and `invoke_subagent`. The browser and research roles use Antigravity built-ins.

| Role ID | Model | Effort | Description |
| --- | --- | --- | --- |
| `frontend_architect` | `inherit` | — | Plan components, tokens and server/client ownership. |
| `ui_visual_critic` | `inherit` | — | Critique hierarchy, type, color and anti-slop craft. |
| `a11y_ux_auditor` | `inherit` | — | Check keyboard, motion, contrast and semantics. |
| `browser_qa_runner` | `flash` | — | Verify live UI behavior with the Antigravity browser. |
| `fast_doc_scout` | `flash_lite` | — | Find relevant documentation, catalog entries and symbols. |

### `codex_offload_profiles` · 5 roles

Each profile has a 272k context window. Use `codex-dispatch` for investigation or scoped writes and `codex-review` for the independent review.

| Role ID | Model | Effort | Description |
| --- | --- | --- | --- |
| `deep_recon_tracer` | `gpt-6.3-astra` | `ultra` | Trace multi-file call chains and isolate root causes. |
| `architecture_challenger` | `gpt-6.3-astra` | `ultra` | Independently critique architecture and migration plans. |
| `backend_implementer` | `gpt-6.3-astra` | `ultra` | Implement scoped APIs, CLI commands, hooks, state and tests. |
| `hard_debugger` | `gpt-6.3-astra` | `ultra` | Reproduce async failures and repair multi-file invariants. |
| `appsec_diff_reviewer` | `gpt-6.3-astra` | `ultra` | Independently audit sensitive or >80-line changes in two passes. |

### `specialist_blueprints` · 6 roles

Load one blueprint through `AgentRouter` or `define_subagent` for a domain question. Request up to five findings with evidence.

| Role ID | Model | Effort | Description |
| --- | --- | --- | --- |
| `database_architect` | `inherit` | — | Design indexes, normalized schemas and compatible migrations. |
| `devops_engineer` | `inherit` | — | Design reproducible builds, deployment gates and rollback. |
| `qa_automation_engineer` | `inherit` | — | Build deterministic unit, integration and E2E coverage. |
| `performance_engineer` | `inherit` | — | Measure Web Vitals, tail latency, memory and query cost. |
| `technical_writer` | `inherit` | — | Keep operational and design documentation grounded in code. |
| `security_auditor` | `inherit` | — | Provide the independent AgentRouter security gate. |

### Escalation matrix and guardrails

| Trigger | Owner and action |
| --- | --- |
| UI, CSS, browser checks or quick research | Gemini keeps visual ownership. Use `browser` on `flash` or `research` on `flash_lite`. |
| Trivial single-file edit | Gemini handles **≤ 15 lines** under the shipped [project rules](configs/rules/AGENTS.md). A workspace that explicitly raises this limit to **≤ 20 lines** can keep edits of 16–20 lines with Gemini. |
| Multi-file investigation or a risky design | Use read-only `codex-dispatch --role recon` for a caller trace or `--role think` for independent critique. |
| Logic above the local limit, including all changes **> 20 lines**, logic spanning **≥ 2 files**, or a backend/test loop | Give `--role impl` or `--role hard` an isolated worktree, explicit `--scope` and a reproducible check. Keep visual changes with Gemini. |
| Diff over 80 lines, auth, security, database or concurrency change | Run `codex-review` or `codex-dispatch --role review`. Check behavior, authorization and validation first, then duplication and dead code. |

1. Start writes from a clean, recorded HEAD. Pass the target path, dispatch ID, prompt file and owned paths. Use `--worktree --scope` where supported. When the launcher creates worktrees automatically, pass `--scope` and confirm isolation. Never use `--in-place`.
2. Cap implementation at **two rounds**. Treat `SCOPE_VIOLATION` **exit code 3** as a hard stop under the scoped dispatch contract. Reject out-of-scope files even if the tests pass. **Codex never commits or pushes.**
3. Gemini inspects staged, unstaged and untracked files against the allowed paths, reruns an independent check and confirms the base is unchanged. Apply only the reviewed changes, then repeat the check.

For [global role sync](BOOTSTRAP.md), compare the ten-role TOML with `~/.gemini/config/agents.toml` and local orchestration rules. Preserve custom roles, check global skill names and launcher availability, back up the old file and reload the host. `agents-kit agents validate` checks the project registry's skill dependencies. Host registration and model access need their own smoke test.

## Workflows and delivery templates

### Twelve SDLC recipes

Each recipe gives a trigger, a skill lookup, a procedure and a verification gate. Adapt its paths and runner to the application.

| Recipe | Use it when | Evidence to bring back |
| --- | --- | --- |
| [01 · Feature development](configs/workflows/recipes/01-feature-development-workflow.md) | A feature crosses UI, API or persistence boundaries | Frozen contract, happy path, failure case and build results |
| [02 · Bug diagnosis and repair](configs/workflows/recipes/02-bugfix-and-diagnosis-workflow.md) | A regression or intermittent failure needs a reproducer | First bad value and a regression test that fails before the fix |
| [03 · Refactoring and deep modules](configs/workflows/recipes/03-refactoring-and-deep-modules-workflow.md) | Callers duplicate logic or depend on internals | Original contract checks and before/after behavior |
| [04 · Online database migration](configs/workflows/recipes/04-database-migration-workflow.md) | Two application versions must share a schema | Query plans, resume test and rollback rehearsal |
| [05 · Git collaboration and release](configs/workflows/recipes/05-git-collaboration-and-release-workflow.md) | A reviewed patch is ready for release | Clean diff, green CI and rollback artifact |
| [06 · Dual-Brain Codex offload](configs/workflows/recipes/06-dual-brain-codex-offload-workflow.md) | A second model should trace, challenge, implement or review | Owned paths, inspected diff and independent check |
| [07 · Parallel swarm delivery](configs/workflows/recipes/07-parallel-swarm-delivery-workflow.md) | Authors can work against a shared contract | Approved SHAs, overlap check and integration results |
| [Model and prompt evaluation](configs/workflows/recipes/ai-model-evaluation.md) | A model, prompt, retrieval strategy or tool changes | Faithfulness, recall, safety and prompt cost |
| [Terraform deployment](configs/workflows/recipes/cloud-terraform-deployment.md) | Infrastructure or permissions change | Reviewed plan, health probes and drift check |
| [Expo mobile release](configs/workflows/recipes/expo-mobile-release.md) | A release needs a binary or compatible OTA update | Device, OS, build ID and smoke results |
| [Product launch with gstack](configs/workflows/recipes/gstack-product-launch.md) | A hypothesis needs a measurable launch | Completed core action and a single completion event |
| [k6 load test](configs/workflows/recipes/k6-load-test-pipeline.md) | A hot path needs a capacity check | Workload, tail latencies and failures against the SLO |

**Parallel safety with `/swarm`** — freeze the base SHA and assign one owner per path, including tests, generated files and shared contracts. Give each author an isolated checkout. Send intermediate handoffs directly to the read-only `@verifier` with workspace, branch, SHA and checks. `@monitor` tracks blockers. The verifier rejects overlap or drift and returns failures to the author. Only approved SHAs reach `@coordinator`, who integrates in dependency order and runs the post-merge suite.

### Three executable pipelines

| Antigravity pipeline | Inputs | Result |
| --- | --- | --- |
| [parallel_codebase_audit.py](configs/workflows/pipelines/parallel_codebase_audit.py) | `target_paths`, `max_findings` | Read-only architecture, security and UI/accessibility reviews with deduplicated findings in severity order |
| [staged_feature_pipeline.py](configs/workflows/pipelines/staged_feature_pipeline.py) | `feature_goal`, `fe_scope`, `be_scope`, `verify_cmd` | Frozen contract, disjoint frontend/backend tracks and a combined verification gate with `ready_to_land` |
| [skill_catalog_qa.py](configs/workflows/pipelines/skill_catalog_qa.py) | `skill_dirs`, `min_lines`, `check_git_diff` | Local metadata, link and depth checks followed by batched agent critique |

Inspect the schema or run offline self-checks from the kit root. A live verdict requires Antigravity.

```bash
python3 configs/workflows/pipelines/staged_feature_pipeline.py --describe
for script in configs/workflows/pipelines/*.py; do
  python3 "$script" --validate || exit 1
done
```

> [!NOTE]
> A successful `--validate` means the pipeline's self-check ran. Check `local_scan.violations` separately. The [catalog QA scanner](configs/workflows/pipelines/skill_catalog_qa.py) limits names and descriptions to 200 characters, flags unfinished markers and checks references. Its standard-library parser accepts only simple YAML fields. A guide can pass the CI linter and still need review here.

<details>
<summary><strong>Antigravity run_workflow examples</strong> · audit, feature delivery and catalog QA</summary>

Use the matching call in a host that provides `run_workflow` and the agent runtime. The helper reads scripts from the kit root and appends the awaited entry point. Set the feature paths and verification command for the target application before running the write workflow.

```python
from pathlib import Path

def pipeline(name):
    source = Path("configs/workflows/pipelines", name).read_text(encoding="utf-8")
    return source + "\nawait run_pipeline(globals().get('args', {}))"

run_workflow(
    Script=pipeline("parallel_codebase_audit.py"),
    Description="Review routing and its tests",
    Args={"target_paths": ["core", "tests"], "max_findings": 5},
)

run_workflow(
    Script=pipeline("staged_feature_pipeline.py"),
    Description="Deliver a paginated product list",
    Args={
        "feature_goal": "Paginate products and preserve the active filter",
        "fe_scope": ["src/ui"],
        "be_scope": ["src/api", "tests"],
        "verify_cmd": "python3 -m unittest discover -s tests",
    },
)

run_workflow(
    Script=pipeline("skill_catalog_qa.py"),
    Description="Review active guides and critique changed skills",
    Args={"skill_dirs": [], "min_lines": 110, "check_git_diff": True},
)
```

</details>

### Templates and context hook

The [template directory](configs/workflows/templates/) contains **17 delivery templates plus one editor rules template**. Pick the artifact that records the next decision.

| Purpose | Files |
| --- | --- |
| Requirements and planning · 5 | `SPEC-TEMPLATE.md`, `SRS-TEMPLATE.md`, `PLAN-TEMPLATE.md`, `TICKET-TEMPLATE.md`, `GLOSSARY-TEMPLATE.md` |
| Architecture and review · 5 | `ADR-TEMPLATE.md`, `DATABASE-SCHEMA-TEMPLATE.md`, `PRINCIPLES-CHEAT-SHEET.md`, `PR-TEMPLATE.md`, `README-TEMPLATE.md` |
| Infrastructure and release · 5 | `DOCKERFILE-PATTERNS.md`, `GITHUB-ACTIONS-WORKFLOW.md`, `kubernetes-deployment.yaml`, `terraform-main.tf`, `expo-app-config.json` |
| Evaluation and load · 2 | `eval-prompt-matrix.yaml`, `k6-load-script.js` |
| Editor rules · 1 | `CURSORRULES-TEMPLATE.md` for Cursor and Windsurf |

The single [context-mode hook](configs/workflows/hooks/context-mode.json) invokes `context-mode` for `SessionStart`, `PreToolUse`, `PostToolUse` and `PreCompact`. Hosts using the hook need that executable on their path.

## Complete CLI reference

The [CLI parser](bin/agents-kit) exposes **21 subcommands**. Prefix each example with `agents-kit` or `./bin/agents-kit`. Use `-h` or `--help` at the root or after any subcommand. Square brackets mark optional positional arguments. Optional targets and `--project` default to the current directory.

### Installation and diagnostics

| Command | Options | Example and behavior |
| --- | --- | --- |
| `setup-env` | `--symlink-bin` | `setup-env --symlink-bin` creates the local CLI link. Without it, update existing Bash/Zsh startup files. |
| `install TARGET` | `--preset PRESET`, `--host HOST`, `--copy`, `--dry-run`, `--force`, `--backup` | `install . --preset web --host claude --dry-run` previews a managed install. |
| `sync [TARGET]` | `--dry-run`, `--force`, `--backup` | `sync . --dry-run` previews updates from the current kit. |
| `uninstall [TARGET]` | `--dry-run` | `uninstall . --dry-run` previews manifest-based removal. |
| `doctor` | `--project DIR`, `--json`, `--fix`, `--dry-run` | `doctor --project . --fix --dry-run` previews broken skill symlink repairs. |
| `audit [TARGET]` | — | `audit .` reports manifest, skill directory and rule-file presence. |

**Presets** · `auto` (default), `fullstack`, `full`, `web`, `backend`, `ai`, `mobile`, `data`, `systems`, `devops`, `security`, `minimal`. See [preset definitions](core/presets.py).

**Hosts** · `antigravity` (default), `claude`, `codex`, `copilot`, `cursor`, `windsurf`, `all`. Use `--backup` to preserve replaced files. `--force` permits overwrites. `--copy` changes how directory-based installs deliver skills. Antigravity uses a filtered manifest.

### Discovery and planning

| Command | Options | Example and behavior |
| --- | --- | --- |
| `list` | — | `list` shows curated skills, profiles and workflows. |
| `route QUERY` | `--top N`, `--json` | `route "React Hook Form" --top 2` searches the compact index. |
| `recommend TASK` | `--project DIR`, `--top N`, `--explain`, `--json` | `recommend "debug FastAPI timeouts" --explain` adds project context and ranking reasons. |
| `search QUERY` | — | `search "postgres"` finds related guides by keyword. |
| `plan TASK` | `--project DIR`, `--json` | `plan "add checkout validation" --json` proposes an orchestration plan. |
| `reference [TOPIC]` | — | `reference` lists guides. `reference wcag` previews the first matching filename. |

Both commands default to five results. [`route`](core/cli.py) searches the full verified index. `recommend` uses the project's stack and limits results to mounted skills when the project has `.agents/skills.json` or `.agents/skills/`.

### Packaging and catalog maintenance

| Command | Options | Example and behavior |
| --- | --- | --- |
| `build-packs` | `--kit-dir DIR`, `--output-dir DIR`, `--max-per-pack N`, `--copy`, `--json` | `build-packs --max-per-pack 12 --json` builds smaller packs. The default and ceiling are 22. The default uses relative symlinks. |
| `quarantine-stubs` | `--kit-dir DIR`, `--min-lines N`, `--dry-run`, `--index-only`, `--output FILE` | `quarantine-stubs --min-lines 45 --dry-run` previews moves. An explicit `--output` writes an index even during a dry run. |
| `import-github SOURCE` | `--category NAME`, `--skills CSV`, `--exclude CSV`, `--upstream LABEL`, `--force`, `--include-stubs`, `--no-sync`, `--json` | `import-github anthropics/skills --category design-uiux --skills frontend-design --json` filters a repository. The default category is `frontend-mastery`. |
| `add SOURCE` | `--target DIR`, `--skill NAME`, `--force` | `add ./vendor/skills --target . --skill form-checks` copies a matching folder to the project's `.agents/skills/`. |
| `export-skills-json` | `-o FILE` or `--output FILE` | `export-skills-json -o ./skills-export.json` writes a universal manifest. The default is `catalog/skills.json`. |
| `create-skill NAME` | `--domain NAME`, `--description TEXT` | `create-skill form-checks --domain frontend-mastery` scaffolds a kebab-case skill. The default domain is `engineering-core`. |

### Roles, integrations and tests

| Command | Actions and options | Example and behavior |
| --- | --- | --- |
| `agents [ACTION]` | `list` (default), `validate` | `agents validate` exits with status 1 for missing skills or an empty or invalid registry. |
| `mcp [ACTION] [NAME]` | `list` (default), `doctor`, `verify NAME`, `--json` | `mcp doctor --json` exits with status 1 when `portability_ok` is false. `mcp verify context-mode` reports one local setup in text. JSON output applies to list and doctor. |
| `test` | — | `test` runs standard-library unittest discovery in the kit's test directory. |

The [MCP catalog](configs/mcp/servers.json) declares **10 servers** — `context-mode`, `filesystem`, `postgres`, `sqlite`, `github`, `puppeteer`, `memory`, `brave-search`, `docker` and `sentry`. Portability, local binary availability and configuration are separate checks. Confirm connectivity in the target host.

## Multi-host compatibility

All managed installs record `.agents/agents-kit.manifest.json` and copy recipes, templates and references under `docs/`. The table lists the additional [planner outputs](core/planner.py). Check discovery with a real lookup in each host.

| `--host` | Generated project files | Discovery and limits |
| --- | --- | --- |
| `antigravity` | `AGENTS.md`, `.agents/agents.toml`, `.agents/skills.json` | Filtered category mounts. Register roles in the host. Native plugins are a separate option. |
| `claude` | `CLAUDE.md`, `.claude/skills/` | Project instructions and skill folders. [Plugin metadata](configs/claude-plugin/plugin.json) is available separately. |
| `codex` | `AGENTS.md`, `.agents/agents.toml`, `.agents/skills/` | Project rules and directory discovery. Check the launcher separately for scoped worktrees. |
| `copilot` | `.github/copilot-instructions.md`, `.github/agents/*.agent.md`, `.github/hooks/context-mode.json`, `.agents/skills/` | Copilot reads instructions and 22 Markdown profiles. Skill references depend on host support. |
| `cursor` | `.cursorrules`, `.agents/skills/` | Template-based project rules. Reference skill paths explicitly where needed. |
| `windsurf` | `.windsurfrules`, `.agents/skills/` | The same rules template targets Windsurf's filename. Check tool access separately. |

`--host all` plans the combined rule files and both `.agents/skills/` and `.claude/skills/` trees. Select `--host antigravity` explicitly for the bounded `.agents/skills.json` install.

## Benchmarks and CI

### Routing accuracy and latency

The v5.0 reference run used **Python 3.12.3** with `pytest` and `yaml` imports blocked. The [routing benchmark](tests/benchmark_routing.py) covers **50 English and Vietnamese cases** — 40 engineering requests, five small local edits and five unrelated prompts. The last ten exercise when to skip routing or delegation.

| Metric | Reference run | Target |
| --- | ---: | ---: |
| Top-1 skill accuracy | **94.0%** · 47/50 | ≥ 80% |
| Top-3 skill recall | **100.0%** · 50/50 | ≥ 90% |
| Agent selection accuracy | **92.0%** · 46/50 | ≥ 85% |
| Chatter and trivial edits bypassed | **100.0%** · 10/10 | 100% |
| Average routing latency | **1.80 ms/query** | < 50 ms/query |

A skill hit requires an expected match in the requested ranks. Agent scoring accepts the expected primary or secondary role. All ten bypass cases must return `no_match` with no skills and no delegation. Timing covers skill and agent routing after initialization, excluding process startup and model execution. Latency varies by machine and load. The [benchmark report](docs/benchmarks/routing-results.md) records a separate run. The tests enforce all four accuracy targets. Latency is a performance target.

### Token estimates

[tools/token_benchmark.py](tools/token_benchmark.py) uses the task **“Debug Java Spring Boot authentication failure with JWT tokens”** and estimates one token per four characters. Savings use Mode A as the baseline.

| Mode | Prompt contents | Estimated tokens | Savings |
| --- | --- | ---: | ---: |
| A · Unbounded raw loading | All 155 active catalog guides | **334,111** | Baseline |
| B · Agents-kit progressive routing | Task and the top two recommended guides | **5,051** | **98.49%** |
| C · Context Mode FTS5 sandboxed extraction | Task and a fixed excerpt simulating filtered output | **47** | **99.99%** |

Mode C illustrates the size of a bounded response. The script uses a simulated excerpt without querying a live FTS5 index. These estimates describe prompt size for one task. They do not measure retrieval quality, billing or end-to-end latency.

### CI quality gates

[GitHub Actions](.github/workflows/ci.yml) runs on pushes and pull requests targeting `main` with **Python 3.11 and 3.12**. The six steps require zero third-party Python packages. Both the architecture and GitHub importer tests use standard-library `unittest`.

| Gate | v5.0 reference result |
| --- | --- |
| Unit and end-to-end discovery | **79 tests passed**, including [20 architecture tests](tests/test_v5_architecture.py) and [2 importer tests](tests/test_github_importer.py) |
| Routing benchmark | **3 tests passed** across the 50-case dataset |
| Skill linter and reference checks | **166/166 valid**, 0 errors, 0 warnings |
| Kit doctor | `kit_healthy: true` |
| Agent validation | **16/16 ready**, 0 missing dependencies |
| MCP doctor | `portability_ok: true` across 10 server definitions |

Run the same six commands from the checkout root. The final loop adds offline workflow validation. Read the JSON health fields and scanner counts alongside the exit codes.

```bash
set -e
python3 -m unittest discover -s tests -p "test_*.py"
python3 tests/benchmark_routing.py
python3 tools/skill_linter.py
./bin/agents-kit doctor --json
./bin/agents-kit agents validate
./bin/agents-kit mcp doctor --json

for script in configs/workflows/pipelines/*.py; do
  python3 "$script" --validate
done
```

Reproduce the separate prompt-size comparison with `python3 tools/token_benchmark.py`.

## Repository layout and contributing

### Repository layout

```text
Agent-kit/
├── .agents/skills.json            Development workspace allowlist
├── .github/workflows/ci.yml       Python verification matrix
├── bin/agents-kit                 CLI entry point and argument parser
├── catalog/                       skills.json and router-index.json
├── configs/
│   ├── agents/                    Project and global TOML registries, profiles/
│   ├── claude-plugin/             Claude plugin metadata
│   ├── mcp/                       Server declarations and setup notes
│   ├── rules/                     AGENTS.md and Copilot instructions
│   └── workflows/                 recipes/, pipelines/, templates/, hooks/
├── core/                          Detection, routing, planning, manifests, hosts/
├── docs/                          architecture/, benchmarks/, compatibility/
├── packs/                         Generated by build-packs, ignored by Git
├── references/frontend/           Six focused reference guides
├── skills/
│   ├── <category>/<skill>/        Production SKILL.md and supporting files
│   └── _incubator/                Isolated drafts
├── tests/                         Unit, integration and routing benchmarks
├── tools/                         Lint, scaffold, import, quarantine and measure
├── BOOTSTRAP.md                   Installation and registration checks
└── pyproject.toml                 Version, Python requirement and MIT license
```

### Documentation map

| Guide | Open it to… |
| --- | --- |
| [Bootstrap](BOOTSTRAP.md) | Install the CLI, check workspace mounts and sync global roles safely. |
| [Project rules](configs/rules/AGENTS.md) | Check the six ambient policies and shipped dispatch thresholds. |
| [MCP setup](configs/mcp/README.md) | Review the server catalog and local prerequisites. |
| [Baseline audit](docs/architecture/BASELINE-AUDIT.md) | Trace historical counts and the v5.0 acceptance checks. |
| [Skill routing](docs/architecture/skill-routing.md) | Select a guide, understand quarantine and prepare a promotion. |
| [Agent routing](docs/architecture/agent-routing.md) | Understand role readiness and delegation decisions. |
| [Host adapters](docs/architecture/host-adapters.md) | Inspect generated files and verify host discovery. |
| [Orchestration](docs/architecture/orchestration.md) | Scope a worktree, inspect the handoff and land a reviewed patch. |
| [Orchestration upgrade plan](docs/architecture/orchestration-upgrade-plan.md) | Check registry paths, launcher isolation and integration milestones. |
| [Routing results](docs/benchmarks/routing-results.md) | Compare benchmark runs and reproduce measurements. |
| [IDE compatibility](docs/compatibility/IDE-COMPATIBILITY.md) | Check host-specific capabilities and limitations. |

### Contributing a skill

1. Scaffold a new directory with `./bin/agents-kit create-skill form-checks --domain frontend-mastery --description "Check validation and recovery in forms"`.
2. Replace the scaffold with actionable steps, failure modes, working references and a reproducible check. The [promotion guide](docs/architecture/skill-routing.md) asks for at least 110 lines for new or upgraded guides. Preserve attribution for imported material.
3. Run `python3 tools/skill_linter.py`. Preview `./bin/agents-kit quarantine-stubs --dry-run` before refreshing the catalogs with `./bin/agents-kit quarantine-stubs`. Review the generated diff and confirm a distinctive query finds your guide.
4. Run `python3 -m unittest discover -s tests -p "test_*.py"` and `python3 tests/benchmark_routing.py`. Include the query, expected match and observed checks in your change description.

### License and attribution

Agents-kit is licensed under **MIT** as declared in [pyproject.toml](pyproject.toml). Imported guides retain their upstream notices and license terms. Consult each guide's license and `.upstream.json` for provenance.

[Back to the top](#agents-kit-v50)
