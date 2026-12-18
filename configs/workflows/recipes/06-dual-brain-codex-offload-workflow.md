# Dual-Brain Codex offload

**Trigger** Gemini needs a second model for tracing, critique, implementation or review.
**On-demand skills** Run `agents-kit route "dual brain scoped implementation review"`. Load only the matching guides.

## Execution

1. Gemini is Thin Coordinator. Keep UI/CSS, trivial single-file edits <=15 lines and live QA (`browser`, `flash`). Use `research` on `flash_lite` for quick lookups. Offload multi-file recon, plan critique, backend and tests to `gpt-6.3-astra` with `ultra` effort.
2. Check `git status --short`. A worktree starts at HEAD. Resolve `WARN_UNCOMMITTED_IN_MAIN` with the owner before relying on pending changes. Set a unique `DISPATCH_ID`. Write `/tmp/codex-task-<tag>.md` with goal, owned paths, `path:line` anchors and one verification command. Never paste full files or secrets.
3. Select `--role recon|think|impl|hard`. Keep recon and think read-only. For a write, use the following from the clean target, substituting the actual tag and paths. Check `codex-dispatch --help` first. If worktree isolation is automatic and the flag is unsupported, omit only `--worktree`. Never use `--in-place`.

```bash
DISPATCH_ID="api-$(date +%s)-$$"
codex-dispatch --role impl --target-path "$PWD" --worktree \
  --scope path/a,path/b --dispatch-id "$DISPATCH_ID" \
  --prompt-file /tmp/codex-task-api.md
```

   Require bounded `read_file` slices, surgical `edit_file` and test evidence. For one correction, repeat with the same ID, focused feedback and `--resume "$SESSION_ID"`. Stop after two rounds.
4. Independently audit >80 changed lines or auth, DB or concurrency edits. Run `codex-review` on the worker diff or `codex-dispatch --role review`. Check regressions and security, then duplication and dead code.

## Verification gate

5. Gemini requires zero `SCOPE_VIOLATION`. Inspect `git -C "$WORKTREE" status --short`, `git -C "$WORKTREE" diff --stat` and focused diffs, including new files. Run one independent check in the worktree. Apply the reviewed changes to the unchanged main workspace only if they apply cleanly. Recheck scope and tests there. Codex never commits or pushes.
