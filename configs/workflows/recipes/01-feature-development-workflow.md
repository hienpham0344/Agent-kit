# Feature development

**Trigger** A new user-visible capability crosses a UI, API or persistence boundary.

**On-demand skills** Run `agents-kit route "feature contract writing plans TDD"`. Open the best one or two matches.

## Execution

1. Use `read_file` (<= 80 lines) on the entry point and closest test. Capture one happy path, one failure and exclusions in `configs/workflows/templates/SPEC-TEMPLATE.md`.
2. Freeze request, response, validation and error behavior. List acceptance checks and distinct UI and API files. Request `codex-dispatch --role think` for risky assumptions.
3. Write a failing acceptance test. Give logic and unit tests to `codex-dispatch --role impl --worktree --scope src/api,tests`, adapting paths to the plan. Limit work to two rounds.
4. Gemini uses `edit_file` for UI, including pending, empty and error states. Exercise keyboard and retry paths in the browser. Reconcile both diffs against the contract.

## Verification gate

Run `git diff --check`, `npm run build` and `npm test` or project equivalents. Record command exits, acceptance evidence and rollback trigger. Block on scope drift or an untested failure path.
