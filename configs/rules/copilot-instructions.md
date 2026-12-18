# Agents-kit v5.0 for Copilot

Follow `configs/rules/AGENTS.md` and the v3.0 roles in `configs/agents/agents.toml`.
Run `agents-kit route "<task keywords>"` and load only 1-2 matching SKILL.md files.

- Inspect code and tests with `read_file` (StartLine/EndLine, <= 80 lines). Never invent APIs. Preserve style with atomic `edit_file` changes. Bound logs with `| tail -n 30`.
- Keep types strict and domain logic isolated. Validate external inputs, propagate typed errors and redact secrets and PII.
- In Antigravity, keep UI and final checks with Gemini. Use `codex-dispatch --role impl --worktree --scope <paths>` for heavy logic and tests, max two rounds. Use `codex-review` for sensitive or >80-line diffs.
- Verify build, types, lint and edge-case tests. Inspect `git status` and `git diff`. Report commands, outcomes and unverified items. Never force-push or push without permission.
