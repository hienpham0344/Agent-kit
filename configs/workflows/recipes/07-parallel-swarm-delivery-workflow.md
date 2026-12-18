# Parallel /swarm delivery

**Trigger** Multiple authors can deliver independently against one frozen contract.
**On-demand skills** Run `agents-kit route "dual brain parallel ownership verification"`. Load `dual-brain-routing` when available.

## Execution

1. `@coordinator` freezes the main SHA and assigns disjoint file scopes, including tests and generated outputs. Assign shared contracts to one owner. Give each author a separate `workspace: "share"` checkout. Start a read-only `@verifier` with `workspace: "inherit"` and an `@monitor` to track blocked workers and deadlines.
2. Each Gemini author runs `git checkout -b swarm/<worker>` from that base, inspects bounded `read_file` slices and uses surgical `edit_file` for UI. Delegate heavy logic via `codex-dispatch --role impl --worktree --scope <owned> --dispatcher-model "gemini-swarm-<worker>"` with target path, dispatch ID and prompt file. On launchers with implicit worktrees, omit the unsupported `--worktree` flag and confirm isolation. Never use `--in-place`. Inspect the returned diff for `SCOPE_VIOLATION` and run independent local checks. Apply only owned changes. The Gemini author commits a clean branch and never pushes. Codex never commits.
3. Post workspace path, branch, commit SHA and verification summary to `@verifier` ONLY. Never CC `@coordinator` on intermediate handoffs. Save the message cursor and park via `swarm_wait(since=...)`. Recheck and resend the new SHA after any correction.
4. `@verifier` checks `git diff --name-only main...swarm/<worker>` for every branch, compares paths with ownership and rejects any cross-branch overlap. Confirm clean workspaces, unchanged base and matching SHAs. Run branch quality gates. Send defects directly to the affected `@author`. Only after all pass, send `@coordinator [done]` with the branch, SHA, scope and check matrix.

## Verification gate

5. Coordinator verifies the approved SHAs, merges cleanly in dependency order and stops on conflicts or drift. Run `git diff --check` and the full post-merge test suite (e.g. `python3 -m pytest -q`). Report merged revisions and actual results before release.
