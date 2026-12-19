---
name: iterative-solution-design
description: "Use when comparing architectural fixes, migrations or performance strategies. Verify ground-truth contracts, weigh benefits and limits, test mitigations for second-order risks and document residual gaps before a phased rollout."
---

# Iterative Solution Design & Trade-Off Convergence

## When to Use
- Evaluating competing architectural fixes, migrations, or performance strategies before writing invasive code.
- Preventing shallow patches whose mitigations introduce second-order race conditions, lifecycle leaks, or invariant breaks.
- Conducting structured multi-round design reviews until converging on a verified, bounded-risk solution.

## Core 4-Step Convergence Workflow

### 1. Verify Ground-Truth Contracts First
- Read the actual implementation and installed library `.d.ts` / specs (e.g., `node_modules/*/*.d.ts`, database schemas, wire protocols, projection metadata) before assuming API behavior.
- Separate directly observed `path:line` facts from hypotheses; explicitly list any unverified runtime behaviors and test them before locking an option.

### 2. Evaluate Each Candidate Option Across 4 Dimensions
Every candidate design ($O_1, O_2, \dots, O_k$) MUST be scored explicitly across all four axes:
- **Benefits**: Exact bottleneck or defect eliminated and expected measurable gain (latency, memory, throughput, type safety).
- **Drawbacks / Limits**: Workloads not covered, UX/memory/fidelity regressions, operational overhead.
- **Mitigations**: Concrete code or architectural changes required to neutralize each drawback.
- **Second-Order Risks**: New bugs caused *by the mitigation itself* (race conditions, coordinate drift, lifecycle/listener leaks, stale memoized effects, cache stampedes, fallback gaps).

### 3. Iterate Until Convergence
- If a candidate's mitigations introduce severe complexity or correctness hazards (e.g., broken invariants across offline/online modes, dual-write drift), reject or refine it into a Round $N+1$ hybrid candidate.
- Continue iterating until a solution maximizes target gain while preserving all functional, mathematical, security, and cross-mode invariants with bounded implementation risk.

### 4. Surface Residual Gaps & Phased Rollout
- Explicitly list remaining bottlenecks outside the chosen option (e.g., shared data caches, route remounting, client fallbacks, legacy schema cleanup) and propose a deterministic phased execution order.

## Implementation Blueprints

### 1. Structured Trade-Off Convergence Matrix Template
```markdown
### Round 1 — Candidate Comparison
| Option | Primary Benefit | Drawbacks / Limits | Required Mitigations | Second-Order Risks of Mitigations | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **A. In-Memory LRU Cache** | Cuts p95 DB read latency from 45ms -> 2ms | Multi-replica staleness up to TTL | Redis Pub/Sub invalidation hook on write | Pub/Sub drop during reconnect leaves permanent stale key without versioned TTL floor | Refine -> Round 2 |
| **B. Materialized View** | Single indexed lookup, strong SQL consistency | `REFRESH CONCURRENTLY` lags real-time writes by 30s | Hybrid delta union with recent `updated_at > watermark` | Duplicate row boundary at exact watermark timestamp unless deduplicated by `DISTINCT ON (id)` | Refine -> Round 2 |

### Round 2 — Converged Hybrid Design
- **Selected Architecture**: Option A2 (Version-keyed cache `tenant:{id}:v{ver}` + 60s hard TTL + monotonic version bump in Postgres).
- **Why It Converges**: Eliminates Pub/Sub message-loss staleness completely; worst-case fallback on cache miss is a single indexed read.
```

### 2. High-Frequency Second-Order Risk Catalog
When auditing a candidate's **Mitigations**, probe these six recurring second-order hazards:
1. **Cache Invalidation & Retry Races**: Does an out-of-order retry or slow replica read repopulate a deleted cache entry with stale pre-mutation data?
2. **Debounce / Batching Tail Latency & Flush Loss**: If writes are buffered or debounced to cut I/O, what happens on tab close, pod `SIGTERM`, or route transition?
3. **Optimistic UI Rollback Drift**: If two optimistic mutations overlap and the first fails while the second succeeds, does naive state snapshot rollback erase the second mutation?
4. **Coordinate / Projection Desynchronization**: When downsampling, virtualizing, or offloading canvas/WebGL layers to workers, do hit-testing and resize observers stay pixel-aligned during zoom/DPR changes?
5. **Lifecycle & Cancellation Leaks**: Do newly added background pollers, `BroadcastChannel` listeners, or streams clean up deterministically on error and unmount?
6. **Fallback Stampede (Thundering Herd)**: When the primary fast path degrades and triggers a fallback query, do 1,000 concurrent callers overwhelm the fallback database without singleflight coalescing?

### 3. Cross-Mode Invariant Audit Checklist
Before declaring convergence, verify every invariant row holds under normal, degraded, and concurrent execution:

```text
[x] Ground-Truth API Verified   : Checked actual installed types/source, zero guessed flags
[x] Concurrency / Ordering      : Out-of-order responses or retries cannot overwrite newer state
[x] Resource Lifecycle          : AbortControllers, timers, DB sessions, and listeners clean up on unmount/error
[x] Cross-Mode Parity           : SSR/CSR, light/dark, mobile/desktop, or batch/streaming preserve identical semantics
[x] Rollback / Degradation Path : Feature flag or fallback restores baseline behavior without data loss
```

### 4. Automated Monotonic Invariant Check (Python)
```python
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class VersionedEntry:
    version: int
    payload: str


def apply_monotonic_update(
    current: VersionedEntry | None,
    incoming: VersionedEntry,
) -> VersionedEntry:
    """Guarantees out-of-order mitigation packets never regress state."""
    if current is not None and incoming.version <= current.version:
        return current
    return incoming


def verify_convergence_invariants() -> None:
    s0 = apply_monotonic_update(None, VersionedEntry(version=2, payload="v2"))
    # Simulate delayed stale packet from second-order retry race:
    s1 = apply_monotonic_update(s0, VersionedEntry(version=1, payload="stale-v1"))
    assert s1.version == 2 and s1.payload == "v2", "Monotonic invariant violated!"
```

### 5. Phased Execution Plan Output Format
Always conclude converged design notes with an ordered, independently verifiable rollout sequence:
1. **Phase 1 — Instrumentation & Guardrails**: Land invariant assertions, metrics, or dual-read comparison behind a flag.
2. **Phase 2 — Core Converged Mechanism**: Ship the winning architecture with unit + concurrency race tests.
3. **Phase 3 — Residual Gap Cleanup**: Address out-of-scope secondary bottlenecks documented in Step 4.

## Anti-Patterns to Avoid
- **Stopping at Benefit vs. Drawback (2-Column Analysis)**: Ignoring *Second-Order Risks of Mitigations* hides the exact bugs most outages come from (retry storms, invalidation races, memory leaks).
- **Designing Against Assumed Library Signatures**: Proposing options around hallucinated config options instead of inspecting actual `.d.ts` / package source first.
- **False Binary Framing ("Fast & Broken" vs. "Slow & Safe")**: Stopping at Round 1 instead of synthesizing a Round 2 design that preserves invariants while capturing the speedup.
- **Hiding Out-of-Scope Bottlenecks**: Claiming an option solves end-to-end latency when an unmentioned upstream N+1 query dominates 80% of wall time.

## Verification Commands
```bash
# 1. Verify ground-truth symbol definitions before finalizing design options
rg -n "interface |class |def " src/
# 2. Run invariant & concurrency unit checks after implementing converged option
pytest -q
```
