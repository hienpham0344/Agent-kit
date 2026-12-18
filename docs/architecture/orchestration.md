# Orchestration and verification

Gemini is the Thin Coordinator and Final Verification Gate. Start with the [on-demand router](skill-routing.md) and the v3.0 [role registry](agent-routing.md). Keep UI, CSS, browser verification and trivial single-file edits of at most 15 lines with Gemini.

## Dual-Brain loop

1. Inspect `git status --short` and pin the base SHA. A worktree starts at HEAD. Resolve `WARN_UNCOMMITTED_IN_MAIN` before depending on uncommitted inputs.
2. Give `codex-dispatch` a unique dispatch ID, goal, `path:line` anchors, exact file ownership and a check command. For diagnosis use read-only `--role recon`. For independent critique use `--role think`. The target model is `gpt-6.3-astra` with `ultra` effort.
3. Assign `--role impl` or `--role hard` with `--worktree --scope` isolation. Check launcher help for implicit worktrees. Resume once at most using the same ID and focused feedback. Stop on exhausted rounds, unavailable prerequisites or scope violations.
4. For >80 changed lines, auth, DB, concurrency or other sensitive code, use `codex-review` or `--role review`. Inspect security and regressions first, then duplication and dead code.
5. Gemini checks `git -C "$WORKTREE" status --short` and the actual diff, including staged and new files. Require zero `SCOPE_VIOLATION` and run an independent check before applying changes. Recheck after landing. Codex never commits or pushes.

See [recipe 06](../../configs/workflows/recipes/06-dual-brain-codex-offload-workflow.md) for the dispatch command.

## Parallel ownership

In `/swarm`, freeze shared contracts and assign disjoint paths to authors in separate `share` workspaces. A read-only verifier inherits access. A monitor watches for stalled tasks. Authors send branch, workspace, SHA and verification evidence directly to the verifier. Check each branch against its allowlist and every other branch. Route defects back to the responsible author. Only a complete passing matrix reaches the coordinator, who merges the verified SHAs and runs the full suite. See [recipe 07](../../configs/workflows/recipes/07-parallel-swarm-delivery-workflow.md).

## Executable host workflows

Each `configs/workflows/pipelines/*.py` script runs independently. Pass its contents to `run_workflow` with `Args` and append the awaited entry point. Keep automatic scheduling disabled when using this invocation.

```python
run_workflow(
    Script=open("configs/workflows/pipelines/staged_feature_pipeline.py").read()
    + "\nawait run_pipeline(globals().get('args', {}))",
    Description="Implement a scoped feature",
    Args={"feature_goal": "Paginate orders", "fe_scope": ["src/ui"],
          "be_scope": ["src/api", "tests"], "verify_cmd": "pytest -q"},
)
```

Use only trusted operator-supplied verification commands. The planner freezes exact files and acceptance checks. Two workers report patch and test evidence. A persistent verifier checks both diffs, then tests the combined changes. If needed, it applies the inspected patches to a disposable checkout at their common base. Drift, missing evidence or a failed check blocks landing. The pipeline never merges.

For a read-only assessment, `parallel_codebase_audit.py` aggregates architecture, security and UI findings. For catalog changes, `skill_catalog_qa.py` combines local validation with qualitative review. Use `--describe` to inspect schemas and `--validate` for offline checks. Record live host execution separately.
