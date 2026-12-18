# Dual-Brain agent routing · v3.0

[configs/agents/agents.toml](../../configs/agents/agents.toml) is the v5.0 project registry. It declares 16 profiles in `[agents.<id>]` tables. Each `[tiers.<name>]` lists its role IDs, execution plane, invocation method and token budget. The separate 22 Markdown profiles under `configs/agents/profiles/` support Copilot.

| Tier | Ownership | Invocation |
| --- | --- | --- |
| `gemini_native_roles` | Component architecture, visual critique, accessibility, browser QA and documentation scouting | `define_subagent` and `invoke_subagent`, or built-in `browser` on `flash` and `research` on `flash_lite` |
| `codex_offload_profiles` | Deep tracing, plan critique, backend work, hard debugging and independent review | `codex-dispatch` with `gpt-6.3-astra`, `ultra` effort and 272k context, or `codex-review` |
| `specialist_blueprints` | Database, DevOps, QA, performance, writing and security | Select one domain brief when the work is independent |

The [global TOML](../../configs/agents/antigravity-global-agents.toml) shares the first ten roles and uses global skill slugs. Sync it only after reviewing local overrides and `~/.gemini/config/CODEX_ORCHESTRATION.md`. Registry entries describe tools and prompts. The host must still provide the tools and register the role.

## Conservative delegation

`AgentRegistry` in `core/agent_router.py` parses the `agents` map and marks a role ready when its required skills resolve in `SkillRegistry`. A missing TOML yields an empty registry. During migration, check that the loader resolves `configs/agents/agents.toml` while the catalog still resolves from the kit root. Older loaders use `agents/agents.toml`.

1. `AgentRouter` returns `none` for trivial tasks or requests without separate investigative or review work. A technology keyword alone is insufficient.
2. It scores ready candidates by capability, intent and shared skills. With no positive match it falls back to the main agent. One winner yields `specialist`.
3. A distinct ready `security_auditor` can join a security task as an independent gate, yielding `dual`. Older QA gates look for `qa_reviewer`. Verify that mapping before relying on automatic selection of `qa_automation_engineer`.
4. Check `agents-kit agents validate` and inspect actual role IDs. Expect all 16 in the project registry. Tool availability and launcher permissions require separate checks.

## Execution policy

Gemini owns UI and trivial single-file edits of at most 15 lines. Use read-only `recon` and `think` for tracing and critique. Writes use `impl` or `hard`, isolated `--worktree --scope` and at most two rounds. Review sensitive or >80-line changes independently. Gemini inspects the scoped diff and reruns a check before landing. See [orchestration](orchestration.md).
