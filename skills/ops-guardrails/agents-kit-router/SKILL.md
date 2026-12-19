---
name: agents-kit-router
description: "Use to route a task on demand to the top 1-2 verified skills via bin/agents-kit route or catalog/router-index.json. Keep agent context small by reading only the relevant SKILL.md sections."
---

# Agents-Kit On-Demand Skill Router

Keep active system prompts ultra-light by mounting only a minimal baseline (`<= 6–25` workspace skills or a single modular pack) and resolving specialized domain blueprints **on demand** per task. Loading 200+ skill descriptions into every turn wastes thousands of tokens, dilutes attention, and hits host customization limits.

## When to Trigger On-Demand Routing

Invoke this routing workflow whenever a task touches an unfamiliar stack, architecture seam, security boundary, cloud service, or framework not already covered by the currently loaded skills:

- **Backend, API & Data**: FastAPI, Hono, tRPC, NestJS, Go, Rust/Axum, Drizzle, SQLAlchemy, Postgres, Stripe webhooks.
- **Frontend & Design Systems**: Next.js App Router, React 19 actions, TanStack Query/Router/Table, Tailwind v4 tokens, accessibility, motion, game/pixel UI.
- **AI, LLM & MCP**: Vercel AI SDK, OpenAI Responses/Agents SDK, LangGraph, RAG evaluation, MCP Streamable HTTP & OAuth 2.1, prompt caching.
- **Cloud, SRE & Security**: Terraform, Cloudflare Workers, Neon branching, Docker, CI/CD, STRIDE threat modeling, attack trees, SAST, prompt-injection sanitization.

## Fast 3-Step Routing Protocol

### Step 1: Query the Sub-50ms Router CLI

Extract 2–5 concrete technical terms from the user request (framework, protocol, failure mode, or deliverable) and run `agents-kit route`:

```bash
# Default top-5 human-readable lookup (<50ms)
bin/agents-kit route "fastapi sqlalchemy async migrations"

# Compact JSON output or tighter top-2 cap for scripts/subagents
bin/agents-kit route "nextjs app router server actions cache" --top 2 --json
```

If `agents-kit` is installed on `PATH`, run `agents-kit route "<keywords>"` directly. Avoid broad filler words (`"help"`, `"build"`, `"fix"`, `"code"`); use discriminative nouns (`"stripe webhook idempotency"`, `"wcag aria dialog"`, `"stride threat model"`).

### Step 2: Direct Fallback via `catalog/router-index.json`

When shell execution is restricted or you are inspecting a repository checkout without invoking the CLI, filter `catalog/router-index.json` directly with a bounded query or targeted `read_file` slice—never ingest the entire catalog unfiltered:

```bash
jq -r '
  .skills[]
  | select(.tier == "verified")
  | select((.name + " " + .category + " " + (.keywords | join(" ")) + " " + .summary) | test("oauth|mcp"; "i"))
  | "\(.path) (\(.line_count)L) — \(.summary)"
' catalog/router-index.json | head -n 5
```

Each entry in `catalog/router-index.json` carries deterministic routing metadata:

```json
{
  "version": "5.0.0",
  "verified_count": 100,
  "incubator_count": 0,
  "skills": [
    {
      "name": "token-optimization",
      "category": "ops-guardrails",
      "path": "skills/ops-guardrails/token-optimization/SKILL.md",
      "summary": "Minimizes per-turn token consumption across reads, tool outputs, and delegation.",
      "keywords": ["token", "optimization", "context", "budget", "ops-guardrails"],
      "line_count": 390,
      "tier": "verified"
    }
  ]
}
```

### Step 3: Load Only the Top 1–2 Matched `SKILL.md` Files

1. Pick **at most 1–2** verified `SKILL.md` paths whose summaries directly govern the task's riskiest seam.
2. Call `read_file` on the matched `SKILL.md` path (`StartLine: 1, EndLine: 160` first if `line_count > 180`, reading deeper sections only if needed).
3. Extract the architectural constraints, code idioms, anti-patterns, and verification commands, then execute the task without loading unrelated neighbor skills.
4. When delegating to a subagent or `codex-dispatch`, pass the matched `SKILL.md` relative path in the brief rather than pasting its full markdown body into the prompt.

## Hybrid Anti-Token Architecture Rules

| Surface | Cap / Rule | Why It Matters |
| :--- | :--- | :--- |
| **Workspace `.agents/skills.json`** | `<= 25` verified skills (`6` in `Agents-kit` repo) via `entries[].include_only` | Replaces 270+ `.agents/skills/` symlinks with native filtered 1-level category mounts. |
| **Modular Packs (`packs/<pack>/`)** | `<= 22` verified skills per pack, 1-level `skills/<skill>/` symlinks, **no `rules/AGENTS.md`** | Antigravity plugins scan `skills/*/SKILL.md` 1 level deep; omitting pack rules prevents double-rule burn. |
| **On-Demand `read_file` Load** | `1–2` matched `SKILL.md` files per task | Keeps active working memory sharp and avoids instruction interference across unrelated stacks. |
| **Stub Quarantine (`skills/_incubator/`)** | Exclude `< 45`-line stubs from active routing and packs | Prevents shallow placeholder stubs from polluting search rankings or consuming plugin slots. |

## Anti-Patterns to Reject

- **Bulk Symlink Dumping**: Never symlink all `skills/*/*` directories into `.agents/skills/`; use `.agents/skills.json` with `include_only` or modular `packs/<pack-name>`.
- **Speculative Skill Hoarding**: Never read 5–10 `SKILL.md` files "just in case." Load 1 primary skill (plus 1 secondary skill only when crossing two domains, such as FastAPI + Stripe).
- **Routing into `_incubator`**: Never route production tasks to `skills/_incubator/**` stubs (`< 45` lines); upgrade and lint a stub to `>= 110` lines before promoting it back to `skills/<category>/<skill>/`.
- **Full-Catalog Context Reads**: Never call `read_file` across all of `catalog/skills.json` (~100KB); always use `bin/agents-kit route "<query>"` or a bounded filter on `catalog/router-index.json`.

## High-Signal Query Examples & Index Maintenance

| Task Scenario | Recommended Router Query | Expected Primary Match |
| :--- | :--- | :--- |
| Async Python API + DB transactions | `bin/agents-kit route "fastapi sqlalchemy async"` | `stacks` / `architecture-domain` |
| React 19 / Next.js server mutations | `bin/agents-kit route "nextjs server actions cache"` | `frontend-mastery` |
| Threat model & input untrusted data | `bin/agents-kit route "stride threat untrusted sanitizer"` | `security-threat` |
| MCP OAuth 2.1 or tool schema design | `bin/agents-kit route "mcp streamable oauth server"` | `ai-llm` / `engineering-core` |
| Context compaction & subagent budgets | `bin/agents-kit route "token optimization subagent context"` | `ops-guardrails` |

When new verified skills (`>= 45` lines) are authored or promoted out of `skills/_incubator/`, refresh the router index and modular plugin bundles so lookups stay deterministic:

```bash
# Refresh catalog/router-index.json without moving files (--index-only or --dry-run)
python3 tools/quarantine_stubs.py --index-only

# Rebuild 1-level modular Antigravity plugin packs (<= 22 verified skills each)
bin/agents-kit build-packs --output-dir packs
```

## Verification Checklist

- Confirm `python3 tools/skill_linter.py skills/ops-guardrails/agents-kit-router` exits `0` with zero errors or warnings.
- Confirm `bin/agents-kit route "<domain query>"` returns top 5 verified `SKILL.md` paths with 1-line summaries in `< 50ms` and excludes `skills/_incubator/**`.
- Confirm `.agents/skills.json` contains only valid `entries` with `path` and `include_only` arrays totaling `<= 25` verified skills.
