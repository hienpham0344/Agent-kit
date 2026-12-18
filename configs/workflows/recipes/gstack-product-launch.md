# Product launch with gstack

**Trigger** A product hypothesis is ready for a small, measurable launch.

**On-demand skills** Run `agents-kit route "gstack product launch UX verification"`. Open only the planning and UI guides needed for this slice.

## Execution

1. Define one user, urgent problem, core action and success metric. Record a baseline, decision threshold and exclusions in a brief using `configs/workflows/templates/SPEC-TEMPLATE.md`.
2. Inspect existing flows via `read_file` (<= 80 lines). Gemini maps pending, empty, success and error states. Confirm the data contract and recovery path before implementation.
3. Build one vertical slice. Use `edit_file` for the UI. Send logic and tests to `codex-dispatch --role impl --worktree --scope src/api,tests` with precise paths. Verify the failing test first.
4. In a browser, try five malformed or incomplete inputs, keyboard navigation, mobile layout and retry. Check normal text contrast (4.5:1), console errors and privacy-safe completion telemetry.
5. Release to a small cohort after approval. Name an owner for rollback and review conversion and user reports after 24 hours.

## Verification gate

Run `npm test`, `npm run build` and `git diff --check`. Require the core action to succeed end to end and emit exactly one completion event. Halt on data loss or elevated errors.
