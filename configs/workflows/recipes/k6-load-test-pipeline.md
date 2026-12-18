# k6 load test

**Trigger** A hot path, capacity limit or release needs a latency regression check.

**On-demand skills** Run `agents-kit route "k6 load test p95 performance"`. Read one performance guide and one observability guide.

## Execution

1. Confirm an authorized staging endpoint, test window, load ceiling and stop conditions. Inspect `configs/workflows/templates/k6-load-script.js` with `read_file` (<= 80 lines). Use synthetic fixtures and avoid production data.
2. Adapt a project copy via `edit_file`. Model realistic transaction mix, checks, pacing and warm-up. Set explicit thresholds for HTTP failures, p95 and p99. Confirm the generator has spare capacity.
3. Smoke-test low concurrency before ramping. Monitor errors, resource saturation and DB waits throughout warm-up, peak and cooldown. Abort on service distress. Use `codex-dispatch --role recon` to trace regressions.
4. Repeat under identical conditions. Compare steady-state throughput and latency with the baseline, excluding warm-up.

## Verification gate

Run `k6 inspect load_test.js` then `k6 run -e TARGET_URL="${STAGING_URL:?}" load_test.js`. Require exit 0 and compare the template thresholds (p95 <400 ms, p99 <800 ms, failures <1%) against the agreed SLO. Record the workload, revision and metrics.
