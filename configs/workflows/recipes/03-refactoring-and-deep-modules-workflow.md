# Refactoring and deep modules

**Trigger** Repeated caller logic, leaky abstractions or cyclic imports make a change risky.

**On-demand skills** Run `agents-kit route "deep modules codebase design interface"`. Load one design guide and one test guide as needed.

## Execution

1. Map public callers with `git grep -n 'PublicSymbol' | head -n 40` and `read_file` (<= 80 lines). Record API shape, side effects, exceptions, order and baseline latency.
2. Freeze existing behavior in characterization tests. Define a narrow interface that hides implementation decisions. Ask `codex-dispatch --role think` to challenge dependency direction.
3. Move one responsibility at a time via `edit_file`. For cross-module changes use `codex-dispatch --role hard --worktree --scope src/domain,tests` with exact owned paths. Preserve a compatibility adapter while migrating callers.
4. Remove the adapter only after all supported consumers migrate. Review unexpected public exports and dependency changes.

## Verification gate

Run `git diff --stat`, `git diff --check` and the original contract suite, e.g. `python3 -m pytest -q tests`. Compare outputs and timings against baseline. Require no undocumented behavior change.
