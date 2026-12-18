# Online database migration

**Trigger** A schema, index or data change must tolerate overlapping application versions.

**On-demand skills** Run `agents-kit route "database design online migration postgres"`. Load the matching database and rollout guides.

## Execution

1. Use `read_file` (<= 80 lines) to compare schema, readers, writers and existing migrations. Record row counts, lock budget, backup restore evidence and abort thresholds in `configs/workflows/templates/DATABASE-SCHEMA-TEMPLATE.md`.
2. Ask `codex-dispatch --role think` to challenge locks, compatibility and rollback. Expand with an additive migration via `edit_file`. Test old and new clients on a disposable clone.
3. Deploy compatible writers first. Backfill in bounded, idempotent batches with checkpoints. Pause on excess lag or contention. Compare null counts, constraints and representative values.
4. Switch reads gradually. Keep rollback to the previous reader available. Contract in a later release after old clients retire. Require `codex-review` before landing.

## Verification gate

On the clone run `alembic upgrade head` and `alembic current` or equivalents, then integration tests. Check representative reads with `EXPLAIN (ANALYZE, BUFFERS)`. Rehearse interruption, resume and rollback before approval.
