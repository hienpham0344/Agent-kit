# Git collaboration and release

**Trigger** A reviewed change is ready for a pull request or release candidate.

**On-demand skills** Run `agents-kit route "code review verification release CI"`. Load only the review and release checks that apply.

## Execution

1. Run `git status --short` and `git log -5 --oneline`. Confirm base revision, owners and release scope. Preserve unrelated edits. Inspect changed interfaces with `read_file` (<= 80 lines).
2. Use `edit_file` to update release notes and document upgrade, rollback and compatibility in `configs/workflows/templates/PR-TEMPLATE.md`. Keep changes atomic and omit generated debug output.
3. Request `codex-dispatch --role review` or `codex-review` for >80 lines or sensitive paths. Resolve findings with focused tests. Codex never commits or pushes.
4. The authorized maintainer records the reviewed SHA and conventional commit summary. Promote the same tested artifact through staged rollout. Halt on failed probes or error-budget regression.

## Verification gate

Run `git diff --check main...HEAD`, `git diff --stat main...HEAD` and the project release checks, e.g. `npm test && npm run build`. Require green CI, a clean tree and a known rollback artifact. Never force-push.
