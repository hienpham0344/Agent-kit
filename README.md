<div align="center">

# Agents-kit v5.0

**Anti-Token Hybrid Architecture**

Route coding tasks to one or two of 155 verified guides. Gemini coordinates and verifies the work. Codex handles scoped investigation, implementation and review.

[![Interactive Footnote Web Showcase](https://img.shields.io/badge/Interactive%20Footnote%20Web%20Showcase-Live-0f766e?style=flat-square)](https://hienpham0344.github.io/Agent-kit/)
[![Agents-kit CI](https://github.com/hienpham0344/Agent-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/hienpham0344/Agent-kit/actions/workflows/ci.yml)
[![Web Showcase Pages](https://github.com/hienpham0344/Agent-kit/actions/workflows/pages.yml/badge.svg)](https://github.com/hienpham0344/Agent-kit/actions/workflows/pages.yml)

[![Version v5.0.0](https://img.shields.io/badge/Version-v5.0.0-2563eb?style=flat-square)](pyproject.toml)
[![Python 3.11+ | 3.12](https://img.shields.io/badge/Python-3.11%2B%20%7C%203.12-3776ab?style=flat-square&logo=python&logoColor=white)](.github/workflows/ci.yml)
[![Zero runtime dependencies](https://img.shields.io/badge/Dependencies-Zero-087f5b?style=flat-square)](pyproject.toml)
[![License MIT](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](#license-and-attribution)

[![155 Verified Skills](https://img.shields.io/badge/Verified%20Skills-155-6d28d9?style=flat-square)](#complete-skill-catalog-by-category)
[![7 Domain Packs · 95 packed skills](https://img.shields.io/badge/Domain%20Packs-7%20%C2%B7%2095%20skills-0369a1?style=flat-square)](#modular-domain-packs)
[![16 Dual-Brain v3.0 Subagents](https://img.shields.io/badge/Dual--Brain%20v3.0-16%20Subagents-6d28d9?style=flat-square)](#dual-brain-v30-subagents)

[![Estimated token savings 98.49%–99.99%](https://img.shields.io/badge/Token%20savings-98.49%25%E2%80%9399.99%25-087f5b?style=flat-square)](#token-estimates)
[![Routing < 5 ms/query · 100% Top-1](https://img.shields.io/badge/Routing-%3C%205%20ms%2Fquery%20%C2%B7%20100%25%20Top--1-0369a1?style=flat-square)](#routing-accuracy-and-latency)

**[Open the live Interactive Footnote Web Showcase →](https://hienpham0344.github.io/Agent-kit/)**<br>
Try a task in English or Vietnamese, inspect the routing decision and browse all 155 skills.

[**Quickstart**](#quickstart-and-installation) · [**Showcase**](#interactive-web-showcase) · [**Packs**](#modular-domain-packs) · [**All skills**](#complete-skill-catalog-by-category) · [**Roles**](#dual-brain-v30-subagents) · [**CLI**](#complete-cli-reference) · [**Benchmarks**](#benchmarks-and-ci) · [**Docs**](#documentation-map)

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
| [Interactive Web Showcase](#interactive-web-showcase) | [Route one task](#route-one-task) | [Complete skill catalog by category](#complete-skill-catalog-by-category) |

## Why Agents-kit v5.0?

| Problem | Before | With v5.0 |
| --- | --- | --- |
| Startup discovery | The [legacy workspace](docs/architecture/BASELINE-AUDIT.md) exposed 277 skill symlinks. | Antigravity mounts up to 25 selected skills per workspace or up to 22 per native pack. |
| Prompt size | Loading all 155 guides for one debugging task costs an estimated 335,709 tokens. | The [same task](#token-estimates) takes 5,079 tokens with two recommended guides or 47 with a simulated filtered excerpt. |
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
| `agents-kit-core` | 12 | Use on-demand anti-token skill routing and context engineering to guide API, codebase and database design, security hardening, systematic debugging, error handling, Git conflict resolution and CI/CD setup. | Start here for a mixed repository |
| `agents-kit-frontend` | 22 | Build anti-slop UI/UX and data dashboards with WCAG 2.2 accessibility and Tailwind v4 design tokens. Wire Next.js App Router, React 19 Actions, TanStack Query v5, RHF + Zod forms and Zustand, then test with Vitest. | Core + frontend for a web product |
| `agents-kit-backend` | 22 | Build production backend services and typed APIs with deep modules in Python (FastAPI, Pydantic v2, pytest, uv/Ruff), TypeScript (tRPC v11, Hono/Bun, NestJS, Drizzle), Go and Rust/Axum. Integrate Stripe billing and webhooks. | Backend + security for a payments API |
| `agents-kit-ai-mcp` | 10 | Design production LLM agents and MCP servers with OAuth for Streamable HTTP. Use the OpenAI Responses SDK, Vercel AI SDK streaming and LangGraph workflows for tool calling, prompt caching and RAG evaluation. | AI/MCP + backend for an agent service |
| `agents-kit-cloud-sre` | 14 | Deploy cloud infrastructure with modular Terraform IaC, Docker, Cloudflare Workers, Vercel CLI and Neon Postgres branching. Apply SRE guardrails with Prometheus/OTel observability, Git and PR workflows and issue triage. | Cloud/SRE + backend for an on-call team |
| `agents-kit-security` | 7 | Model application and infrastructure threats with STRIDE and attack trees. Derive security requirements, map mitigations, run Semgrep SAST pipelines, sanitize prompt injections and review EVM contract security. | Security + cloud/SRE for infrastructure review |
| `agents-kit-docs-data` | 8 | Automate PDF, Word, PowerPoint and Excel workflows, write READMEs and bundle standalone web artifacts. Build data and ML pipelines with Hugging Face Hub and retrieve scientific datasets from Earthdata. | Docs/data + AI/MCP for a research workflow |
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

## Interactive Web Showcase

The [Interactive Footnote Web Showcase](https://hienpham0344.github.io/Agent-kit/) is a React 18 app in `web/`. Follow a request from the first routing brief to the skills and roles it selects.

- **Pinned Three.js Ring-Field Hero** — Scroll through `[n]` footnotes for each routing brief. GSAP synchronizes the ring field and transitions with your scroll position.
- **Live EN/VI Anti-Token Router Playground** — Enter an English or Vietnamese task to preview the top-K skills and Dual-Brain roles. Try a greeting or a small local edit to see when the router skips delegation.
- **155-Skill Interactive Atlas** — Filter by any of the 16 categories or 7 packs, then open a skill to read its full trigger guidance.
- **Pack & Dual-Brain v3.0 Explorer** — Inspect the 95 slots across 7 Antigravity packs and compare the 16 Gemini and Codex subagent profiles.

From a checkout that includes `web/`, sync the catalog and start the development server. Stop the server before running the production build in the same terminal.

```bash
python3 tools/export_web_catalog.py
npm --prefix web install && npm --prefix web run dev
npm --prefix web run build
```

Track deployments in [Web Showcase Pages](https://github.com/hienpham0344/Agent-kit/actions/workflows/pages.yml) (`.github/workflows/pages.yml`).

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

### Complete skill catalog by category

Each skill links to its source guide. The **Pack** column shows which Antigravity pack includes it by default. The CLI can find all 155 skills, including the 60 marked `Catalog CLI` that fall outside the 95 pack slots.

<details>
<summary><b>ai-llm</b> (9 skills) — Tool calling, prompt caching, retrieval and agent workflows</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`anthropic-prompt-caching-xml`](skills/ai-llm/anthropic-prompt-caching-xml/SKILL.md) | `agents-kit-ai-mcp` | Use when optimizing Anthropic Claude prompt caching for repeated API calls. Separate instructions, context and documents with XML tags, place 5-minute ephemeral cache_control breakpoints after stable prefixes, and check cache creation and read counts. |
| [`function-calling-tool-use`](skills/ai-llm/function-calling-tool-use/SKILL.md) | `agents-kit-ai-mcp` | Use when designing LLM function calling schemas or a Python tool dispatcher. Validate arguments with strict Pydantic v2 models, inject tenant auth from trusted context, and enforce timeouts, idempotency keys, output limits and structured error envelopes for retries. |
| [`langgraph-agent-workflows`](skills/ai-llm/langgraph-agent-workflows/SKILL.md) | `agents-kit-ai-mcp` | Use for stateful AI agent workflows with LangGraph in Python. Define StateGraph reducers, bound cyclical retries, persist thread checkpoints with AsyncPostgresSaver and resume human-in-the-loop approvals with interrupt and Command. |
| [`mcp-streamable-http-oauth-security`](skills/ai-llm/mcp-streamable-http-oauth-security/SKILL.md) | `agents-kit-ai-mcp` | Use when securing remote MCP servers over Streamable HTTP. Review OAuth 2.1 authorization, PKCE and JWT audience checks, validate origins, choose stateful or stateless sessions, gate annotated tools by scope and sanitize output to limit prompt injection. |
| [`openai-responses-agents-sdk`](skills/ai-llm/openai-responses-agents-sdk/SKILL.md) | `agents-kit-ai-mcp` | Use for Python integration with the OpenAI Responses API and Agents SDK. Define strict JSON Schema output with Pydantic, route typed handoffs through Runner, bound tool loops, apply input and output guardrails and exclude PII from tracing. |
| [`rag-evaluation`](skills/ai-llm/rag-evaluation/SKILL.md) | `agents-kit-ai-mcp` | Use for retrieval-augmented generation (RAG) evaluation and regression tests when answers lack support in retrieved passages. Build a golden dataset, measure faithfulness, answer relevance, context recall and precision with Ragas, and tune retrieval or grounding based on failures. |
| [`token-optimization-tricks`](skills/ai-llm/token-optimization-tricks/SKILL.md) | `agents-kit-ai-mcp` | Use when reducing token costs and latency in LLM agents. Apply progressive disclosure, narrow file reads to matching lines, bound shell output, compact tool and subagent reports and keep prompt cache prefixes stable with deterministic tool ordering. |
| [`vector-database-ops`](skills/ai-llm/vector-database-ops/SKILL.md) | `agents-kit-ai-mcp` | Use when choosing vector database similarity metrics for pgvector, Qdrant or Pinecone. Compare cosine, dot product and L2 distance, weigh HNSW against IVFFlat and tune a pgvector index for retrieval with tenant metadata filters. |
| [`vercel-ai-sdk-streaming-agents`](skills/ai-llm/vercel-ai-sdk-streaming-agents/SKILL.md) | `agents-kit-ai-mcp` | Use to build streaming chat and multi-step agents with the Vercel AI SDK. Bound streamText tool loops with stopWhen and stepCountIs, validate generateObject schemas, render useChat message parts and handle provider failures. |

</details>

<details>
<summary><b>architecture-domain</b> (10 skills) — API contracts, domain models, databases and design documents</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`api-and-interface-design`](skills/architecture-domain/api-and-interface-design/SKILL.md) | `agents-kit-core` | Guides stable API and interface design. Use when designing APIs, module boundaries, or any public interface. Use when creating REST or GraphQL endpoints, defining type contracts between modules, or establishing boundaries between frontend and backend. |
| [`authoring-developer-guide`](skills/architecture-domain/authoring-developer-guide/SKILL.md) | `agents-kit-backend` | Use to write or revise a developer guide for an SDK, library, API, CLI or framework. Turn feature specs and API references into a verifiable first call, runnable integration examples, troubleshooting steps and migration notes. |
| [`authoring-technical-design`](skills/architecture-domain/authoring-technical-design/SKILL.md) | `agents-kit-core` | Use to write or review a technical design document for one feature or component. Trace requirements to architecture decisions, interfaces and data flows, then specify tradeoffs, failure handling, verification, migration strategy and rollback criteria. |
| [`authoring-test-plan`](skills/architecture-domain/authoring-test-plan/SKILL.md) | `agents-kit-backend` | Use to create or amend a risk-based QA test plan. Map requirements and acceptance criteria to executable cases, select test levels, specify environments and data, and define measurable security, performance and release criteria. |
| [`codebase-design`](skills/architecture-domain/codebase-design/SKILL.md) | `agents-kit-core` | Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module's interface, find deepening opportunities, decide where a seam goes, make code more testable or AI-navigable, or when another skill needs the deep-module vocabulary. |
| [`database-design`](skills/architecture-domain/database-design/SKILL.md) | `agents-kit-core` | Use when designing a database schema or planning zero-downtime migrations for PostgreSQL, MySQL, SQLite or MongoDB. Map entities in a Mermaid ERD, define SQL DDL and integrity constraints, select indexes and plan expand-and-contract rollouts. |
| [`design-patterns`](skills/architecture-domain/design-patterns/SKILL.md) | `agents-kit-backend` | Use to select or review software design patterns when refactoring code or designing services. Compare GoF patterns, Hexagonal Architecture, Repository and Unit of Work, CQRS, Transactional Outbox and Circuit Breaker against concrete coupling and failure risks. |
| [`domain-modeling`](skills/architecture-domain/domain-modeling/SKILL.md) | `agents-kit-backend` | Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR. |
| [`improve-codebase-architecture`](skills/architecture-domain/improve-codebase-architecture/SKILL.md) | `Catalog CLI` | Use when a codebase is hard to change or test because behavior spans shallow modules. Identify deepening opportunities, compare before and after diagrams in a self-contained HTML report and work through the chosen refactor's constraints. |
| [`project-document-discovery`](skills/architecture-domain/project-document-discovery/SKILL.md) | `agents-kit-backend` | Use when deciding which project documents to produce or revising a documentation plan after a scope change. Map product capabilities in capability-map.yaml and record shared and per-capability deliverables with depends_on links in manifest.yaml. |

</details>

<details>
<summary><b>cloud-infra</b> (3 skills) — Cloudflare deployments, Postgres branches and Terraform modules</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`cloudflare-workers-pages`](skills/cloud-infra/cloudflare-workers-pages/SKILL.md) | `agents-kit-cloud-sre` | Use when deploying edge applications on Cloudflare Workers and Pages. Configure KV namespaces and D1 bindings in Wrangler, implement health checks in a TypeScript fetch handler and stream other requests upstream. |
| [`neon-postgres-branching`](skills/cloud-infra/neon-postgres-branching/SKILL.md) | `agents-kit-cloud-sre` | Use for Neon serverless Postgres branching when pull requests need ephemeral test databases or preview environments. Automate copy-on-write branch creation and cleanup in GitHub Actions, run schema migrations and pool connections with PgBouncer. |
| [`terraform-modular-iac`](skills/cloud-infra/terraform-modular-iac/SKILL.md) | `agents-kit-cloud-sre` | Use when provisioning isolated AWS environments with reusable Terraform modules. Separate development, staging and production state, configure S3 storage and DynamoDB locking, and validate changes with tflint and a saved Terraform plan. |

</details>

<details>
<summary><b>data-ml-analytics</b> (2 skills) — Hugging Face pipelines and Earthdata retrieval</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`huggingface-hub-pipelines`](skills/data-ml-analytics/huggingface-hub-pipelines/SKILL.md) | `agents-kit-docs-data` | Use for Hugging Face Hub integration, Transformers inference and fine-tuning. Load 4-bit quantized models with bitsandbytes, distribute weights across devices, configure PEFT LoRA or QLoRA adapters and stream datasets that exceed RAM. |
| [`nasa-earthdata-retrieval`](skills/data-ml-analytics/nasa-earthdata-retrieval/SKILL.md) | `agents-kit-docs-data` | Use to retrieve and subset NASA Earth observation data from Earthdata CMR, SVS, GEOS-CF OPeNDAP and GIBS. Normalize timestamps, units and source metadata into validated time-series observations for visualization or sonification. |

</details>

<details>
<summary><b>design-uiux</b> (29 skills) — Visual design, accessibility, game interfaces and UI reviews</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`better-accessibility`](skills/design-uiux/better-accessibility/SKILL.md) | `agents-kit-frontend` | Use to audit and fix accessibility against WCAG 2.2 A and AA. Walk flows with a keyboard and screen reader, check focus, ARIA labels, form errors, zoom and reduced motion, and tie each finding to a criterion or a blocked task. |
| [`better-colors`](skills/design-uiux/better-colors/SKILL.md) | `agents-kit-frontend` | Use to build or audit a color palette. Generate neutral, accent and status ramps, map values to semantic tokens, convert between hex and OKLCH, and measure contrast using the actual foreground and background colors. |
| [`better-interface`](skills/design-uiux/better-interface/SKILL.md) | `agents-kit-frontend` | Use for a cross-disciplinary review of a screen, flow or whole interface. Consolidate evidence on accessibility, layout, writing, typography, color, UI polish and motion into one report ranked by user impact. |
| [`better-layout`](skills/design-uiux/better-layout/SKILL.md) | `agents-kit-frontend` | Use when a responsive layout loses alignment, grouping or reading order as content changes. Adjust spacing and shrink rules, use logical properties for RTL and check resizing, clipping and longer translations. |
| [`better-motion`](skills/design-uiux/better-motion/SKILL.md) | `agents-kit-frontend` | Use when designing UI motion or tuning transitions and springs. Choose duration, easing, scale and distance for entrances, exits, icon swaps, shared layout animation and drag, and respect reduced-motion preferences. |
| [`better-typography`](skills/design-uiux/better-typography/SKILL.md) | `agents-kit-frontend` | Use to review typography and fix text rendering. Check font loading, type scale, visual heading hierarchy, line height, letter spacing, wrapping, truncation, tabular numbers and punctuation across screen sizes. |
| [`better-ui`](skills/design-uiux/better-ui/SKILL.md) | `agents-kit-frontend` | Use to polish UI surfaces and icons once interactions work. Calculate nested border radii, adjust optical alignment and layered shadows, match SVG strokes to text weight and limit hover effects to supported pointers. |
| [`better-writing`](skills/design-uiux/better-writing/SKILL.md) | `Catalog CLI` | Use to write or review interface copy for labels, buttons, errors, empty states and confirmations. Keep product terminology consistent, give readers a clear next action and compose whole strings for translation. |
| [`brandkit`](skills/design-uiux/brandkit/SKILL.md) | `Catalog CLI` | Use to generate brand-kit images, brand guidelines boards or identity decks. Develop a logo concept and present its construction, color system, typography, image direction and digital and physical mockups in a coordinated panel layout. |
| [`browser-testing-with-devtools`](skills/design-uiux/browser-testing-with-devtools/SKILL.md) | `Catalog CLI` | Use when testing or debugging a live browser page with Chrome DevTools MCP. Inspect the DOM, capture console errors and network requests, profile performance and verify visual output with screenshots. Requires a configured chrome-devtools MCP server. |
| [`build-design`](skills/design-uiux/build-design/SKILL.md) | `Catalog CLI` | Use to implement UI from a Figma file or supplied design image. Map frames and states to existing project tokens and components, compare rendered screenshots at each specified width and report deviations and missing states. |
| [`explain-interface`](skills/design-uiux/explain-interface/SKILL.md) | `Catalog CLI` | Use when asked how a website, visual effect or animation works. Inspect the live URL to explain the contributing CSS layers and measurements, or reconstruct a plausible technique from a screenshot and label the inferences. |
| [`frontend-design`](skills/design-uiux/frontend-design/SKILL.md) | `agents-kit-frontend` | Use when choosing a visual direction for a new frontend or redesigning an existing UI. Ground the hero, imagery, typography, palette and copy in the product, then critique the implementation against the brief. |
| [`frontend-ui-engineering`](skills/design-uiux/frontend-ui-engineering/SKILL.md) | `Catalog CLI` | Builds production-quality, accessible, responsive user-facing UIs. Use when building or modifying interfaces and pages, creating components, implementing layouts, meeting WCAG accessibility requirements, managing state, or when the output needs to look and feel production-quality rather than AI-generated. |
| [`full-output-enforcement`](skills/design-uiux/output-skill/SKILL.md) | `Catalog CLI` | Use when a long LLM response must include complete code or multiple written deliverables. Check for placeholders, omissions and truncation, and split at a clean boundary with a precise continuation point if the token limit intervenes. |
| [`game-ui-design`](skills/design-uiux/game-ui-design/SKILL.md) | `Catalog CLI` | Use when designing game HUDs and menus for controllers, TVs and handhelds. Choose diegetic, spatial or overlay layers, map 2D focus navigation and input glyphs, set safe zones and check readability and accessibility during play. |
| [`game-ui-frontend`](skills/design-uiux/game-ui-frontend/SKILL.md) | `Catalog CLI` | Use to implement DOM HUDs and menus over Canvas or WebGL browser games. Keep the playfield visible, style overlays with CSS theme tokens, isolate menu input from pointer lock and throttle simulation updates to the UI. |
| [`high-end-visual-design`](skills/design-uiux/soft-skill/SKILL.md) | `Catalog CLI` | Use for high-end visual design and motion on websites. Pair typography and spacing with a consistent layout and texture, build layered cards and inset buttons, and tune magnetic hover effects, navigation reveals and scroll animations. |
| [`image-to-code`](skills/design-uiux/image-to-code-skill/SKILL.md) | `Catalog CLI` | Use when designing a website from generated visual references. Create fresh images for each section, extract typography, spacing, color and layout hierarchy, then implement matching responsive frontend code without redundant nested cards. |
| [`impeccable`](skills/design-uiux/impeccable/SKILL.md) | `agents-kit-frontend` | Use to design, redesign, critique, audit, polish or animate a frontend: websites, landing pages, dashboards, app UI, components, native iOS/Android screens, or a design system (DESIGN.md). |
| [`industrial-brutalist-ui`](skills/design-uiux/brutalist-skill/SKILL.md) | `Catalog CLI` | Use for industrial brutalist interfaces on data-heavy dashboards, portfolios or editorial sites. Choose Swiss industrial print or a tactical CRT terminal style, then apply rigid grids, oversized headings, monospace telemetry and restrained analog effects. |
| [`interface-review`](skills/design-uiux/interface-review/SKILL.md) | `agents-kit-frontend` | Use to review UI regressions in a branch, pull request, commit range or uncommitted diff. Compare both sides of each change, trace affected screens and classify new or worsened interface issues in accessibility, layout, copy, typography, color and motion. |
| [`minimalist-ui`](skills/design-uiux/minimalist-skill/SKILL.md) | `Catalog CLI` | Use for minimalist editorial interfaces with strong typographic contrast, warm monochrome palettes and muted pastel accents. Build flat bento grids with generous whitespace and subtle motion, avoiding gradients and heavy shadows. |
| [`performance-optimization`](skills/design-uiux/performance-optimization/SKILL.md) | `Catalog CLI` | Optimizes application performance across frontend, backend, queries, and databases. Use when performance requirements exist, when you suspect performance regressions, when Core Web Vitals or load times need improvement, when N+1 query patterns need fixing, or when profiling reveals bottlenecks. |
| [`pixel-art-sprites`](skills/design-uiux/pixel-art-sprites/SKILL.md) | `Catalog CLI` | Use to create pixel-art character sprites, low-frame animation cycles and seamless tilesets. Check silhouettes at native scale, build limited hue-shifted palettes, align atlas pivots and frame timings, and map terrain with 4-bit autotiling. |
| [`pixel-platformer-craft`](skills/design-uiux/pixel-platformer-craft/SKILL.md) | `Catalog CLI` | Use when building a 2D HTML5 Canvas pixel platformer. Snap drawing to integer pixels, bake sprite slices into animation frames and build a compact DOM HUD with touch controls, stepped 16-bit RPG borders and readable Vietnamese diacritics. |
| [`redesign-existing-projects`](skills/design-uiux/redesign-skill/SKILL.md) | `Catalog CLI` | Use to redesign an existing website or app while preserving behavior and its CSS stack. Audit typography, layout, surfaces, content and interaction states, then prioritize fixes for generic AI design patterns, missing feedback and weak visual hierarchy. |
| [`viewport-audit`](skills/design-uiux/viewport-audit/SKILL.md) | `agents-kit-frontend` | Use to audit responsive layouts from a narrow mobile viewport to a wide desktop. Sweep routes and breakpoint widths, fix overflow, clipping and wrapping issues, and capture annotated before and after screenshots where a browser is available. |
| [`web-design-guidelines`](skills/design-uiux/web-design-guidelines/SKILL.md) | `agents-kit-frontend` | Use to review UI code for accessibility, UX and Web Interface Guidelines compliance. Apply the bundled Vercel rules to specified files or glob patterns and report each finding with its file and line number. |

</details>

<details>
<summary><b>developer-productivity</b> (1 skill) — Google Workspace automation</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`google-workspace-automation`](skills/developer-productivity/google-workspace-automation/SKILL.md) | `Catalog CLI` | Use to automate Google Workspace in Python with least-privilege service accounts. Batch Google Sheets updates, configure Drive access for document generation, send Gmail alerts and back off with jitter when API requests hit quota limits. |

</details>

<details>
<summary><b>documents-media</b> (6 skills) — Office files, PDFs, READMEs and standalone web artifacts</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`docx`](skills/documents-media/docx/SKILL.md) | `agents-kit-docs-data` | Use to create, read or edit Microsoft Word documents and templates (.docx, .dotx). Build reports with docx-js, headings, a TOC, tables and images, edit XML for comments or tracked changes, then validate and render the result. |
| [`pdf`](skills/documents-media/pdf/SKILL.md) | `agents-kit-docs-data` | Use to process PDF files with Python or CLI tools. Extract text and tables with pdfplumber, OCR scanned pages, create reports with ReportLab, fill forms, merge or split documents, rotate or watermark pages and manage password protection with pypdf or qpdf. |
| [`pptx`](skills/documents-media/pptx/SKILL.md) | `agents-kit-docs-data` | Use to create, inspect or edit PowerPoint slide decks and templates (.pptx, .potx). Build slides with PptxGenJS, reuse layouts, add native charts and speaker notes, reorder slides in XML and verify the file and rendered slides. |
| [`readme-crafting`](skills/documents-media/readme-crafting/SKILL.md) | `agents-kit-docs-data` | Use to create or review a GitHub README.md. State the project's purpose, add status badges and a Mermaid architecture diagram, provide installation steps and a runnable quickstart, and document configuration, repository layout and contribution links. |
| [`web-artifacts-builder`](skills/documents-media/web-artifacts-builder/SKILL.md) | `agents-kit-docs-data` | Suite of tools for creating elaborate, multi-component claude.ai HTML artifacts using modern frontend web technologies (React, Tailwind CSS, shadcn/ui). Use for complex artifacts requiring state management, routing, or shadcn/ui components - not for simple single-file HTML/JSX artifacts. |
| [`xlsx`](skills/documents-media/xlsx/SKILL.md) | `agents-kit-docs-data` | Use to create, read, clean or format Excel spreadsheets and tabular data (.xlsx, .xlsm, .xltx, .csv, .tsv). Handle bulk data with pandas, edit formulas and styles with openpyxl, then recalculate in LibreOffice and check for formula errors. |

</details>

<details>
<summary><b>engineering-core</b> (15 skills) — Implementation, debugging, testing, code review and delegation</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`code-review-excellence`](skills/engineering-core/code-review-excellence/SKILL.md) | `Catalog CLI` | Use for an independent code review of a pull request or to establish review standards. Check architecture, correctness, security and test quality, separate blocking defects from suggestions and give the author an actionable verdict. |
| [`code-simplification`](skills/engineering-core/code-simplification/SKILL.md) | `Catalog CLI` | Use when refactoring working code for clarity without changing behavior. Flatten nested conditionals, remove redundant abstractions and verify that outputs, side effects, errors and edge cases stay the same after each change. |
| [`dispatching-parallel-agents`](skills/engineering-core/dispatching-parallel-agents/SKILL.md) | `Catalog CLI` | Use when two or more independent tasks can run in parallel without shared state or sequential dependencies. Give each agent a focused scope and expected output, then review results, check for conflicts and verify the combined changes. |
| [`executing-plans`](skills/engineering-core/executing-plans/SKILL.md) | `Catalog CLI` | Use when implementing a written plan yourself in the current session without per-task subagents. Follow each task's red-green steps, record verification in the plan ledger and prepare the whole branch for a final review. |
| [`finishing-a-development-branch`](skills/engineering-core/finishing-a-development-branch/SKILL.md) | `Catalog CLI` | Use when implementation is complete and tests pass. Identify the base branch and worktree, present options for a local merge, pull request or keeping the branch, and clean up the workspace according to the chosen path. |
| [`incremental-implementation`](skills/engineering-core/incremental-implementation/SKILL.md) | `Catalog CLI` | Use when a multi-file feature or implementation plan needs smaller, verifiable steps. Choose vertical, contract-first or risk-first slices, keep each increment buildable and tested, and use feature flags to control rollout and rollback. |
| [`mcp-builder`](skills/engineering-core/mcp-builder/SKILL.md) | `agents-kit-ai-mcp` | Guide for creating high-quality MCP (Model Context Protocol) servers that enable LLMs to interact with external services through well-designed tools. Use when building MCP servers to integrate external APIs or services, whether in Python (FastMCP) or Node/TypeScript (MCP SDK). |
| [`receiving-code-review`](skills/engineering-core/receiving-code-review/SKILL.md) | `Catalog CLI` | Use when receiving code review feedback before implementing suggestions. Clarify ambiguous requests, verify technical claims against the codebase, explain disagreements with evidence and test accepted changes individually. |
| [`requesting-code-review`](skills/engineering-core/requesting-code-review/SKILL.md) | `Catalog CLI` | Use to request an independent code review after a task or major feature and before merging. Give the reviewer the requirements, change summary and base and head Git SHAs, then triage findings by severity. |
| [`software-engineering-principles`](skills/engineering-core/software-engineering-principles/SKILL.md) | `Catalog CLI` | Apply foundational software engineering principles including SOLID, YAGNI, KISS, DRY vs AHA, Law of Demeter, and Fail-Fast. Use when reviewing code architecture, refactoring smells, preventing premature abstraction, ensuring single responsibility, or designing clean class/module interfaces. |
| [`subagent-driven-development`](skills/engineering-core/subagent-driven-development/SKILL.md) | `Catalog CLI` | Use when executing an implementation plan with independent tasks in the current session. Dispatch a fresh subagent for each task, review spec compliance and code quality, resolve findings and run a final review across the branch. |
| [`systematic-debugging`](skills/engineering-core/systematic-debugging/SKILL.md) | `Catalog CLI` | Use when investigating a bug, test failure or unexpected behavior. Reproduce the issue, trace data across component boundaries, compare working cases and test one hypothesis at a time before fixing and verifying the root cause. |
| [`test-driven-development`](skills/engineering-core/test-driven-development/SKILL.md) | `Catalog CLI` | Use when implementing a feature or bugfix with test-driven development (TDD). Follow red-green-refactor by watching a focused test fail, writing the minimum code to pass it, then refactoring while the suite stays green. |
| [`verification-before-completion`](skills/engineering-core/verification-before-completion/SKILL.md) | `Catalog CLI` | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running verification commands and confirming output before making any success claims; evidence before assertions always |
| [`webapp-testing`](skills/engineering-core/webapp-testing/SKILL.md) | `Catalog CLI` | Use to test local web applications with Python Playwright. Start servers with the supplied helper, inspect the rendered DOM for selectors, exercise UI flows and debug E2E failures with browser screenshots and console logs. |

</details>

<details>
<summary><b>frontend-mastery</b> (22 skills) — Web frameworks, forms, state management and component tests</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`angular-signals-modern`](skills/frontend-mastery/angular-signals-modern/SKILL.md) | `Catalog CLI` | Use when building Angular 18/19 standalone components with reactive Signals. Derive state with computed, isolate side effects with effect, and combine signal inputs and models with OnPush or zoneless change detection. |
| [`better-auth-passkeys-multitenant`](skills/frontend-mastery/better-auth-passkeys-multitenant/SKILL.md) | `Catalog CLI` | Use when configuring Better-Auth authentication for a multi-tenant app. Set up WebAuthn passkeys and two-factor auth, scope authorization to organization roles and manage secure session cookies and renewal. |
| [`break`](skills/frontend-mastery/break/SKILL.md) | `Catalog CLI` | Use to stress test one UI component on a temporary page. Derive reachable scenarios from props, slots and data, render fixtures in a single column, and mark visible failures for review. |
| [`dashboard-tables-charts-architecture`](skills/frontend-mastery/dashboard-tables-charts-architecture/SKILL.md) | `agents-kit-frontend` | Use when building high-density SaaS analytics dashboards. Combine TanStack Table v8 server-side filtering, virtualized rows and sticky column pinning with URL filter sync, KPI cards and responsive Recharts or Visx charts. |
| [`i18n-localization-architecture`](skills/frontend-mastery/i18n-localization-architecture/SKILL.md) | `Catalog CLI` | Use for Next.js SSR and RSC internationalization with next-intl. Configure locale routing, type-check message keys, format ICU plurals, numbers and dates, and adapt layouts for RTL with logical CSS properties. |
| [`motion-choreography-microinteractions`](skills/frontend-mastery/motion-choreography-microinteractions/SKILL.md) | `Catalog CLI` | Use to choreograph 60fps UI microinteractions with Motion v12 layoutId and AnimatePresence. Combine shared elements, CSS scroll-driven animations and the View Transitions API with reduced-motion fallbacks. |
| [`nextjs-app-router-deep-dive`](skills/frontend-mastery/nextjs-app-router-deep-dive/SKILL.md) | `agents-kit-frontend` | Use when designing Next.js 15/16 App Router pages with async request APIs, RSC streaming and client boundaries. Apply 'use cache' and tag revalidation, secure Server Actions, and build modals with parallel and intercepting routes. |
| [`react-19-actions-hooks`](skills/frontend-mastery/react-19-actions-hooks/SKILL.md) | `agents-kit-frontend` | Use for React 19 Actions and concurrent forms with useActionState, useOptimistic and useFormStatus. Unwrap streamed promises with use(), handle native ref cleanup and preserve React Compiler purity. |
| [`react-hook-form-zod`](skills/frontend-mastery/react-hook-form-zod/SKILL.md) | `agents-kit-frontend` | Use when building accessible forms with React Hook Form (RHF) and Zod v3/v4. Validate discriminated unions, isolate useFieldArray updates with useWatch and map Server Action errors back to fields. |
| [`resend-react-email`](skills/frontend-mastery/resend-react-email/SKILL.md) | `Catalog CLI` | Use to build and send transactional emails with Resend and React Email. Create typed templates, handle delivery errors and idempotency, verify SPF/DKIM and track bounces and complaints through webhooks. |
| [`shadcn-tailwind-v4-design-tokens`](skills/frontend-mastery/shadcn-tailwind-v4-design-tokens/SKILL.md) | `agents-kit-frontend` | Use when building a CSS-first shadcn/ui design system with Tailwind CSS v4. Map semantic OKLCH colors to @theme inline tokens, compose CVA variants with Radix Slot and prevent dark mode hydration mismatches during SSR. |
| [`state-machine`](skills/frontend-mastery/state-machine/SKILL.md) | `Catalog CLI` | Use to render every reachable state of one UI component on a throwaway page. Inject mock data at the data boundary, switch between states and recheck each state as the component changes. |
| [`tanstack-query-v5-caching`](skills/frontend-mastery/tanstack-query-v5-caching/SKILL.md) | `agents-kit-frontend` | Use for TanStack Query v5 server state and caching. Build typed queryOptions factories, stream RSC data through HydrationBoundary, roll back optimistic mutations from snapshots and delegate errors with throwOnError. |
| [`tanstack-router-url-state`](skills/frontend-mastery/tanstack-router-url-state/SKILL.md) | `Catalog CLI` | Use when managing type-safe URL state with TanStack Router. Validate search parameters with Zod, prefetch TanStack Query data in route loaders, isolate errors with route boundaries and adapt shared filters to Next.js with nuqs. |
| [`typescript-advanced-type-gymnastics`](skills/frontend-mastery/typescript-advanced-type-gymnastics/SKILL.md) | `Catalog CLI` | Use for advanced TypeScript type-level programming. Distinguish IDs with branded types, validate template literal types, unwrap nested promises with generic inference via infer and check shapes with satisfies. |
| [`variant`](skills/frontend-mastery/variant/SKILL.md) | `Catalog CLI` | Use to compare three distinct variants of one UI component with a picker on the real page. Define what varies, explain the tradeoffs, iterate on the chosen version and remove the temporary alternatives. |
| [`vercel-composition-patterns`](skills/frontend-mastery/vercel-composition-patterns/SKILL.md) | `agents-kit-frontend` | Use when refactoring React components with too many boolean props or designing reusable component library APIs. Apply compound components, context providers and lifted state, compare children with render props and adopt React 19 ref conventions. |
| [`vercel-react-best-practices`](skills/frontend-mastery/vercel-react-best-practices/SKILL.md) | `agents-kit-frontend` | Use when writing, reviewing or refactoring React and Next.js code for performance. Apply Vercel guidelines to remove data fetching waterfalls, reduce bundle size, improve server rendering and avoid unnecessary re-renders. |
| [`vercel-react-view-transitions`](skills/frontend-mastery/vercel-react-view-transitions/SKILL.md) | `Catalog CLI` | Use to animate React navigation, shared elements and list reordering with the native View Transition API. Coordinate <ViewTransition> with startTransition, Suspense, addTransitionType and CSS view transition pseudo-elements. |
| [`vitest-react-testing-library`](skills/frontend-mastery/vitest-react-testing-library/SKILL.md) | `agents-kit-frontend` | Use to test React component behavior with Vitest and React Testing Library. Drive interactions with userEvent.setup(), query by accessible role and mock success and error responses at the network boundary with MSW v2 HttpResponse. |
| [`web-accessibility-wcag-aria`](skills/frontend-mastery/web-accessibility-wcag-aria/SKILL.md) | `Catalog CLI` | Use for WCAG 2.2 AA accessibility reviews and WAI-ARIA implementation. Check contrast and 24x24px targets, implement roving tabindex for tabs and focus restoration for dialogs, and audit with Playwright and axe. |
| [`zustand-state-management`](skills/frontend-mastery/zustand-state-management/SKILL.md) | `agents-kit-frontend` | Use when managing client state with Zustand v5 in React and Next.js. Compose TypeScript slices, stabilize selectors with useShallow, isolate SSR stores per request with React Context and guard persist hydration. |

</details>

<details>
<summary><b>mobile-crossplatform</b> (1 skill) — React Native and Expo performance</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`vercel-react-native-skills`](skills/mobile-crossplatform/vercel-react-native-skills/SKILL.md) | `Catalog CLI` | Use when building React Native and Expo mobile apps or tuning list performance and animations. Virtualize large lists with FlashList, memoize rows, use native navigation and configure native modules in monorepos. |

</details>

<details open>
<summary><b>ops-guardrails</b> (15 skills) — Task routing, context budgets, Git, CI/CD and production operations</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`agents-kit-router`](skills/ops-guardrails/agents-kit-router/SKILL.md) | `agents-kit-core` | Use to route a task on demand to the top 1-2 verified skills via bin/agents-kit route or catalog/router-index.json. Keep agent context small by reading only the relevant SKILL.md sections. |
| [`ci-cd-and-automation`](skills/ops-guardrails/ci-cd-and-automation/SKILL.md) | `agents-kit-core` | Use when setting up CI/CD pipelines and automated quality gates in GitHub Actions. Configure lint, type checks, builds, integration and E2E test runners, preview deployments, staged rollouts and rollback plans. |
| [`cloud-and-production-deploy`](skills/ops-guardrails/cloud-and-production-deploy/SKILL.md) | `agents-kit-cloud-sre` | Use when planning production deployments to Vercel, Cloudflare, Railway, Fly.io or a Docker VPS. Configure an Nginx reverse proxy, SSL certificates, CI/CD via GitHub Actions, health checks and rollback steps. |
| [`context-engineering-and-subagents`](skills/ops-guardrails/context-engineering-and-subagents/SKILL.md) | `agents-kit-core` | Use for context window optimization and subagent orchestration in long LLM sessions. Reduce token use with bounded reads and context firewalls, and coordinate Supervisor, Do-and-Judge or parallel fan-out workflows with recursion limits. |
| [`deploy-to-vercel`](skills/ops-guardrails/deploy-to-vercel/SKILL.md) | `agents-kit-cloud-sre` | Use to deploy an app or website to Vercel and return the deployment link. Check team and project linking, choose Git or Vercel CLI deployment and create a preview unless the user explicitly requests production. |
| [`docker-and-containerization`](skills/ops-guardrails/docker-and-containerization/SKILL.md) | `agents-kit-cloud-sre` | Use when containerizing applications with Docker. Write multi-stage Dockerfiles, optimize the build cache, harden runtime images and configure docker-compose.yml with health checks, persistent volumes and isolated networks. |
| [`git-advanced-workflows`](skills/ops-guardrails/git-advanced-workflows/SKILL.md) | `agents-kit-cloud-sre` | Use for advanced Git workflows across feature branches. Clean up history with interactive rebase, cherry-pick commits, locate regressions with bisect, isolate parallel work in worktrees and recover lost commits with reflog. |
| [`git-conflict-resolution`](skills/ops-guardrails/git-conflict-resolution/SKILL.md) | `agents-kit-core` | Use when a Git merge, pull, rebase or cherry-pick stops on conflicts. Inspect unmerged paths, interpret conflict markers, reconcile both sides, verify the result and continue or safely abort the operation. |
| [`git-guardrails-claude-code`](skills/ops-guardrails/git-guardrails/SKILL.md) | `agents-kit-cloud-sre` | Use to set up Claude Code PreToolUse hooks that block dangerous Git commands before execution. Configure project or global guardrails for git push, reset --hard, clean, forced branch deletion and destructive file restores. |
| [`github-pr-and-collaboration`](skills/ops-guardrails/github-pr-and-collaboration/SKILL.md) | `agents-kit-cloud-sre` | Use for GitHub collaboration from branch naming and atomic Conventional Commits through safe git push and pull request (PR) authoring. Prepare PR descriptions, choose semantic version increments and tag releases. |
| [`observability-and-instrumentation`](skills/ops-guardrails/observability-and-instrumentation/SKILL.md) | `agents-kit-cloud-sre` | Use when adding production observability or diagnosing gaps in telemetry. Correlate structured logs, track RED metrics in Prometheus, trace requests with OpenTelemetry and connect SLO-based alerts to runbooks. |
| [`token-optimization`](skills/ops-guardrails/token-optimization/SKILL.md) | `agents-kit-core` | Use to reduce LLM token usage, API cost and slow agent loops. Measure tokens per task, enable prompt caching, compact context history, batch tools, bound verbose outputs and verify the savings. |
| [`triage`](skills/ops-guardrails/triage/SKILL.md) | `agents-kit-cloud-sre` | Use to triage issues and external PRs through a state machine of review roles. Classify and verify reports, request missing information, write agent-ready briefs and flag work that needs human review. |
| [`vercel-cli-with-tokens`](skills/ops-guardrails/vercel-cli-with-tokens/SKILL.md) | `agents-kit-cloud-sre` | Use when deploying or managing Vercel projects with token-based authentication in the Vercel CLI. Resolve team and project IDs, link projects, manage environment variables and deploy without interactive login. |
| [`vercel-optimize`](skills/ops-guardrails/vercel-optimize/SKILL.md) | `agents-kit-cloud-sre` | Use for Vercel cost and performance optimization on deployed Next.js, SvelteKit, Nuxt and supported Astro projects. Collect usage and metrics, narrow source review to flagged routes and verify recommendations against the evidence. |

</details>

<details>
<summary><b>planning-grilling</b> (11 skills) — Product discovery, requirements, specifications and delivery plans</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`brainstorming`](skills/planning-grilling/brainstorming/SKILL.md) | `Catalog CLI` | Use when brainstorming a new feature, component, behavior change or creative project before building it. Clarify goals with concrete questions, confirm your understanding, size the work and capture larger decisions in a written design. |
| [`gstack-product-launch-workflow`](skills/planning-grilling/gstack-product-launch-workflow/SKILL.md) | `Catalog CLI` | Use for the Garry Tan / YC product launch workflow. Scope an MVP to one user problem and metric, design UI states and data, build a vertical slice, run hands-on QA and launch with telemetry and feedback. |
| [`idea-refine`](skills/planning-grilling/idea-refine/SKILL.md) | `Catalog CLI` | Use to refine a vague idea or stress-test a plan through divergent and convergent thinking. Expand options, compare user value, feasibility and differentiation, then document assumptions, success criteria and exclusions. |
| [`iterative-solution-design`](skills/planning-grilling/iterative-solution-design/SKILL.md) | `Catalog CLI` | Use when comparing architectural fixes, migrations or performance strategies. Verify ground-truth contracts, weigh benefits and limits, test mitigations for second-order risks and document residual gaps before a phased rollout. |
| [`problem-based-srs`](skills/planning-grilling/problem-based-srs/SKILL.md) | `Catalog CLI` | Use for Problem-Based Software Requirements Specification (SRS) with the Gorski and Stadzisz methodology. Trace business problems through customer needs to functional and non-functional requirements, then validate the traceability matrix. |
| [`spec-forge`](skills/planning-grilling/spec-forge/SKILL.md) | `Catalog CLI` | Use to create, review or audit a PRD, SRS, technical design or feature specification. Coordinate Spec-Forge workflows, preserve requirement IDs and propagate changes across documents while checking traceability and test coverage. |
| [`srs-authoring`](skills/planning-grilling/srs-authoring/SKILL.md) | `Catalog CLI` | Use to write a Software Requirements Specification (SRS) from scope and user stories. Define testable functional requirements with Gherkin acceptance criteria, measurable non-functional requirements and data and interface constraints. |
| [`to-spec`](skills/planning-grilling/to-spec/SKILL.md) | `Catalog CLI` | Use to turn the current conversation and codebase context into a spec without a new interview. Synthesize user stories, implementation and testing decisions and scope exclusions, then publish to the project issue tracker. |
| [`to-tickets`](skills/planning-grilling/to-tickets/SKILL.md) | `Catalog CLI` | Use to split a plan, spec or conversation into tracer-bullet tickets. Define vertical slices with acceptance criteria and explicit blocking dependencies, then publish them as local files or linked issues on the configured tracker. |
| [`wayfinder`](skills/planning-grilling/wayfinder/SKILL.md) | `Catalog CLI` | Use when work spans multiple agent sessions and key decisions remain open. Create a shared map of decision tickets on the issue tracker, then resolve research, prototype and design questions one at a time. |
| [`writing-plans`](skills/planning-grilling/writing-plans/SKILL.md) | `Catalog CLI` | Use when a spec or set of requirements needs a multi-step implementation plan before coding. Break work into testable tasks with exact file paths, interfaces, TDD steps, verification commands and an execution handoff. |

</details>

<details>
<summary><b>security-threat</b> (8 skills) — Threat modeling, security requirements, scanning and hardening</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`attack-tree-construction`](skills/security-threat/attack-tree-construction/SKILL.md) | `agents-kit-security` | Use to build attack trees that visualize threat paths and reveal defense gaps. Model alternative and required steps with OR and AND nodes, then compare cost, time, skill and likelihood of detection to prioritize defenses. |
| [`external-content-sanitizer`](skills/security-threat/external-content-sanitizer/SKILL.md) | `agents-kit-security` | Use to sanitize untrusted external content from webpages, files, issues and tool outputs. Combine regex and LLM checks for prompt injection, remove flagged passages and halt on high-severity findings. |
| [`sast-configuration`](skills/security-threat/sast-configuration/SKILL.md) | `agents-kit-security` | Use when configuring Static Application Security Testing (SAST) in DevSecOps workflows. Integrate Semgrep, SonarQube or CodeQL scans into CI/CD, write custom rules and tune automated vulnerability detection to reduce false positives. |
| [`security-and-hardening`](skills/security-threat/security-and-hardening/SKILL.md) | `agents-kit-core` | Use for application security audits and hardening against OWASP Top 10 risks. Review input validation, authentication, session controls, XSS and SSRF defenses, dependency supply-chain risks and GDPR/CCPA privacy gaps. |
| [`security-requirement-extraction`](skills/security-threat/security-requirement-extraction/SKILL.md) | `agents-kit-security` | Use to derive security requirements from threat models and business context. Write security user stories with priorities and testable acceptance criteria, map compliance obligations and define security test cases. |
| [`smart-contract-security-evm`](skills/security-threat/smart-contract-security-evm/SKILL.md) | `agents-kit-security` | Use when auditing or hardening EVM smart contracts and Solidity escrow state machines. Review access control, reentrancy and EIP-712 replay defenses, then verify backend transaction receipts, confirmations and event logs. |
| [`stride-analysis-patterns`](skills/security-threat/stride-analysis-patterns/SKILL.md) | `agents-kit-security` | Use for STRIDE threat modeling during system security and architecture reviews. Document spoofing, tampering, repudiation, information disclosure, denial of service and privilege escalation in a matrix linked to control families. |
| [`threat-mitigation-mapping`](skills/security-threat/threat-mitigation-mapping/SKILL.md) | `agents-kit-security` | Use to map identified threats to preventive, detective and corrective security controls. Assess defense-in-depth coverage, prioritize security investments, plan remediation and validate control effectiveness. |

</details>

<details>
<summary><b>stacks</b> (19 skills) — Language tooling, backend services, persistence and billing</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`avalanche-solidity-hardhat`](skills/stacks/avalanche-solidity-hardhat/SKILL.md) | `agents-kit-backend` | Use when writing, compiling, testing or deploying Solidity smart contracts on Avalanche C-Chain or Fuji testnet. Configure Hardhat 3 with viem, apply OpenZeppelin 5.x patterns and run Foundry tests with forge and anvil. |
| [`debugging-strategies`](skills/stacks/debugging-strategies/SKILL.md) | `agents-kit-core` | Use for systematic debugging and root cause analysis of intermittent bugs, performance issues and unexpected production behavior. Reproduce the failure, gather logs and profiling data, test one hypothesis at a time and verify the fix. |
| [`drizzle-orm-postgres-performance`](skills/stacks/drizzle-orm-postgres-performance/SKILL.md) | `agents-kit-backend` | Use to optimize Drizzle ORM on Postgres. Define indexed schemas with $inferSelect, avoid N+1 queries with lateral or explicit SQL joins, and configure pooling, prepared statements and interactive transactions for Neon or Supabase. |
| [`error-handling-patterns`](skills/stacks/error-handling-patterns/SKILL.md) | `agents-kit-core` | Use when designing reliable APIs or implementing error handling across application layers. Classify failures, choose exceptions or Result types, preserve context during error propagation and plan graceful degradation. |
| [`fastapi-async-sqlalchemy2-production`](skills/stacks/fastapi-async-sqlalchemy2-production/SKILL.md) | `agents-kit-backend` | Use to build production FastAPI services with async SQLAlchemy 2.0 and asyncpg. Manage pools with lifespan, configure expire_on_commit=False, inject a Unit of Work, validate Pydantic v2 DTOs and plan zero-downtime Alembic migrations. |
| [`go-clean-concurrency-services`](skills/stacks/go-clean-concurrency-services/SKILL.md) | `agents-kit-backend` | Use when building Go 1.23+ HTTP or ConnectRPC services. Propagate context cancellation, bound concurrency with errgroup, wire sqlc and pgxpool, log JSON with slog and handle graceful shutdown on signals. |
| [`hono-bun-edge-apis`](skills/stacks/hono-bun-edge-apis/SKILL.md) | `agents-kit-backend` | Use to build portable Hono edge APIs on Bun, Cloudflare Workers or Node.js. Type RPC clients with hc<AppType>, validate routes with @hono/zod-openapi and wire ContextVariableMap, JWT and rate-limit middleware. |
| [`nestjs-modular-clean-architecture`](skills/stacks/nestjs-modular-clean-architecture/SKILL.md) | `agents-kit-backend` | Use when structuring NestJS services with modular Clean Architecture. Isolate domain ports from application and infrastructure code, validate DTOs with Zod or ValidationPipe and wire Guards, Interceptors and RFC 9457 exception filters. |
| [`pydantic-v2`](skills/stacks/pydantic-v2/SKILL.md) | `agents-kit-backend` | Use to implement or review Pydantic v2 models and schemas. Constrain fields with Annotated, apply field and model validators, control serialization with model_dump and load configuration with pydantic-settings. |
| [`python-code-style`](skills/stacks/python-code-style/SKILL.md) | `agents-kit-backend` | Use when writing or reviewing Python code style and documentation standards. Apply Ruff linting and formatting, follow naming and import conventions, annotate public interfaces and write Google-style docstrings. |
| [`python-monorepo-architecture`](skills/stacks/python-monorepo-architecture/SKILL.md) | `agents-kit-backend` | Use to design or maintain a Python monorepo with a uv workspace. Define package boundaries and public APIs, enforce an acyclic dependency graph with import-linter and organize shared fixtures and tests across packages. |
| [`python-project-structure`](skills/stacks/python-project-structure/SKILL.md) | `agents-kit-backend` | Use when setting up a Python project or reorganizing its module architecture. Plan flat directory layouts, group cohesive modules, expose public APIs through __init__.py and __all__, and align test files with the source tree. |
| [`python-testing-patterns`](skills/stacks/python-testing-patterns/SKILL.md) | `agents-kit-backend` | Use when writing Python tests or setting up pytest suites for test-driven development. Isolate cases with fixtures and parameterization, test retries with mocks, freeze time with Freezegun and measure coverage. |
| [`python-type-safety`](skills/stacks/python-type-safety/SKILL.md) | `agents-kit-backend` | Use to configure mypy or Pyright for strict Python type checking. Improve type safety with annotations on public signatures, generic classes, structural protocols and guards that narrow union types. |
| [`python-uv-ruff-modern-tooling`](skills/stacks/python-uv-ruff-modern-tooling/SKILL.md) | `agents-kit-backend` | Use to modernize Python tooling with uv workspaces, lockfiles and PEP 723 inline scripts. Replace flake8, isort and Black with Ruff linting and formatting, and configure strict Pyright or mypy checks in pyproject.toml. |
| [`rust-axum-tokio-services`](skills/stacks/rust-axum-tokio-services/SKILL.md) | `agents-kit-backend` | Use when building Rust HTTP services with Axum 0.8 and Tokio. Wire {id} routes, FromRef state and Tower middleware, check sqlx queries at compile time, map thiserror to responses and handle cancellation during shutdown. |
| [`setup-ts-deep-modules`](skills/stacks/setup-ts-deep-modules/SKILL.md) | `agents-kit-backend` | Use when explicitly asked to enforce deep modules in a TypeScript repo. Configure dependency-cruiser so callers reach each package only through public entry points, then test that boundary checks reject imports from hidden subfolders. |
| [`stripe-webhooks-idempotent-billing`](skills/stacks/stripe-webhooks-idempotent-billing/SKILL.md) | `agents-kit-backend` | Use for idempotent Stripe Checkout and Billing Portal integrations. Verify raw-body webhook HMACs with constructEvent, deduplicate events in Postgres and keep subscription state consistent across retries and out-of-order delivery. |
| [`trpc-v11-typesafe-fullstack`](skills/stacks/trpc-v11-typesafe-fullstack/SKILL.md) | `agents-kit-backend` | Use to build end-to-end typesafe tRPC v11 APIs with superjson, auth middleware and TRPCError mapping. Integrate TanStack Query v5 with createTRPCOptionsProxy for React Server Component prefetching and hydration. |

</details>

<details>
<summary><b>testing-performance</b> (1 skill) — Browser automation in the cloud</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`browserbase-cloud-automation`](skills/testing-performance/browserbase-cloud-automation/SKILL.md) | `agents-kit-cloud-sre` | Use for cloud headless browser automation and QA with Browserbase. Connect Playwright to managed Chromium sessions over CDP, inspect session replays, handle CAPTCHA and downloads, and set timeouts to limit cloud costs. |

</details>

<details>
<summary><b>web-advanced-graphics</b> (3 skills) — Motion, video generation and Tailwind performance</summary>

| Skill | Pack | Capabilities & When to Use |
| --- | --- | --- |
| [`framer-motion-animation-patterns`](skills/web-advanced-graphics/framer-motion-animation-patterns/SKILL.md) | `Catalog CLI` | Use when building high-FPS Framer Motion graphics with Motion v12. Trim bundles with LazyMotion, drive pointer effects with MotionValue and springs without React re-renders, and animate FLIP layouts and SVG path drawing. |
| [`remotion-video-generation`](skills/web-advanced-graphics/remotion-video-generation/SKILL.md) | `Catalog CLI` | Use for programmatic video generation and automated rendering with React and Remotion. Compose frame-based sequences with useCurrentFrame, interpolate and spring, and sync Three.js or OffscreenCanvas rendering to the frame clock. |
| [`tailwind-v4-performance`](skills/web-advanced-graphics/tailwind-v4-performance/SKILL.md) | `Catalog CLI` | Use to optimize Tailwind CSS v4 Oxide compilation and browser rendering. Scope @source scanning, reduce @theme inline cascade costs, define @utility rules, animate typed @property values and contain paint in long feeds. |

</details>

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

The [routing benchmark](tests/benchmark_routing.py) covers **50 English and Vietnamese cases** — 40 engineering requests, five small local edits and five unrelated prompts. The reference run and five repeat measurements on **Python 3.12.3** returned the same accuracy and bypass scores.

| Metric | Reference run | Target |
| --- | ---: | ---: |
| Top-1 skill accuracy | **100.0%** · 50/50 | ≥ 80% |
| Top-3 skill recall | **100.0%** · 50/50 | ≥ 90% |
| Agent selection accuracy | **94.0%** · 47/50 | ≥ 85% |
| Chatter and trivial edits bypassed | **100.0%** · 10/10 | 100% |
| Average routing latency | **< 5 ms/query** (2.35 ms measured, hardware-dependent) | < 50 ms/query |

A skill hit requires an expected match in the requested ranks. Agent scoring accepts the expected primary or secondary role. All ten bypass cases must return `no_match` with no skills and no delegation. The tests enforce these four accuracy and bypass targets.

Timing covers skill and agent routing after initialization and excludes process startup and model execution. Typical warm runs finish in **< 5 ms/query** (2.3–2.5 ms on the reference host), though latency varies with hardware and concurrent system load; see the [benchmark report](docs/benchmarks/routing-results.md).

### Token estimates

[tools/token_benchmark.py](tools/token_benchmark.py) uses the task **“Debug Java Spring Boot authentication failure with JWT tokens”** and estimates one token per four characters. Savings use Mode A as the baseline.

| Mode | Prompt contents | Estimated tokens | Savings |
| --- | --- | ---: | ---: |
| A · Unbounded raw loading | All 155 active catalog guides | **335,709** | Baseline |
| B · Agents-kit progressive routing | Task and the top two recommended guides | **5,079** | **98.49%** |
| C · Context Mode FTS5 sandboxed extraction | Task and a fixed excerpt simulating filtered output | **47** | **99.99%** |

Mode C illustrates the size of a bounded response. The script uses a simulated excerpt without querying a live FTS5 index. These estimates describe prompt size for one task. They do not measure retrieval quality, billing or end-to-end latency.

### CI quality gates

[GitHub Actions](.github/workflows/ci.yml) runs on pushes and pull requests targeting `main` with **Python 3.11 and 3.12**. The six steps require zero third-party Python packages. Both the architecture and GitHub importer tests use standard-library `unittest`.

| Gate | v5.0 reference result |
| --- | --- |
| Unit and end-to-end discovery | **82 tests passed**, including [23 architecture tests](tests/test_v5_architecture.py) and [2 importer tests](tests/test_github_importer.py) |
| Routing benchmark | **3 tests passed** across the 50-case dataset |
| Skill linter and reference checks | **166/166 valid**, 0 errors, 0 warnings |
| Kit doctor | `kit_healthy: true` |
| Agent validation | **16/16 ready**, 0 missing dependencies |
| MCP doctor | `portability_ok: true` across 10 server definitions |

The architecture tests compare active skill paths and trigger descriptions with the catalog, check every skill row against a temporary pack build, verify local README links and require all seven pack descriptions to match the builder.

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
