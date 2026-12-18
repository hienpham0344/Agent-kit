# Bug diagnosis and repair

**Trigger** A reproducible failure, intermittent regression or production alert needs a minimal fix.

**On-demand skills** Run `agents-kit route "systematic debugging regression tests"`. Read only the top relevant guides.

## Execution

1. Capture expected and observed behavior, revision, sanitized input and first failing command. Reproduce on a safe fixture. Record seed, clock and schedule for intermittent failures.
2. Use `read_file` (<= 80 lines) near the first bad value. Ask `codex-dispatch --role recon` for a short caller chain with `path:line` evidence. Disprove at least one alternative cause.
3. Encode the failure as a regression test and observe it fail. Use `edit_file` for a local fix. Delegate races to `codex-dispatch --role hard --worktree --scope src,tests` with narrower actual paths and two rounds maximum.
4. Review adjacent callers and error propagation. Remove temporary diagnostics. Preserve the failing assertion.

## Verification gate

Run `python3 -m pytest -q -k regression` with the actual case selector, then its enclosing suite and `git diff --check`. Require collected passing tests and the original reproduction to succeed. Record remaining uncertainty.
