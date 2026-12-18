# v5.0 orchestration integration plan

Use this checklist to integrate independently delivered changes. A passing configuration check covers only its own stage.

## 1. Resolve paths and dependencies

- Point planner, adapters and registry at `configs/rules/`, `configs/agents/`, `configs/workflows/`, `configs/mcp/` and `configs/claude-plugin/`. Keep the kit root for `skills/` and `catalog/`.
- Load `configs/agents/agents.toml` v3.0 via the `agents` map. Verify 16 ready project roles and 10 matching global roles. Exercise the trivial-task fallback, security gate and QA role mapping.
- Test `agents-kit route` against `catalog/router-index.json` and `catalog/skills.json`. Exclude `skills/_incubator/`. Check one-level packs and the `.agents/skills.json` allowlist limits of 22 per pack and 25 per workspace.

## 2. Exercise the Dual-Brain contract

Use `codex-dispatch` to trace a multi-file bug read-only. Then test a scoped write from a clean base with `--worktree --scope`. Require a stable dispatch ID, a two-round cap and zero `SCOPE_VIOLATION`. Verify the worktree is isolated on each supported launcher. For sensitive or >80-line diffs, inspect both passes of `codex-review` and independently rerun a project check in Gemini.

## 3. Validate workflows

Run the commands below from the kit root. Keep the recipes and templates available independently of the Python runtime.

```bash
python3 -m py_compile configs/workflows/pipelines/*.py
for file in configs/workflows/pipelines/*.py; do
  python3 "$file" --validate || exit 1
done
```

Use the documented `run_workflow` invocation for each script. Check duplicate audit findings, an overlapping FE/BE file assignment, missing test evidence, an invalid skill reference and an empty candidate batch. Verify the host returns the expected structured verdict in each case.

## 4. Rehearse /swarm landing

Assign disjoint scopes from a common base. Exercise branch handoff to `@verifier`, rejection of an overlapping path and resubmission at a new SHA. Require a complete passing matrix before coordinator merges. Run the full post-merge suite and record evidence for each host. If any stage fails, preserve the branch and its diagnostics for the author. Never silently widen ownership.
