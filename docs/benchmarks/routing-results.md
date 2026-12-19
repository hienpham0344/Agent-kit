# Routing and token benchmarks for Agents-kit v5.0

Evaluated on **2026-12-20** with Python 3.12.3.

[`catalog/skills.json`](../../catalog/skills.json) indexes **155 verified skills**.
The linter scans **166 active `SKILL.md` files**, including 11 nested sub-skills.
The **184 drafts** in `skills/_incubator/` are excluded from routing and the default lint run.
[`configs/agents/agents.toml`](../../configs/agents/agents.toml) defines **16 Dual-Brain v3.0 roles**.

## Routing

The [50 cases](../../tests/benchmark_routing.py) cover 29 English and 21 Vietnamese requests.
The 40 engineering tasks span backend development, frontend design and accessibility,
AI and MCP, cloud operations, security, testing, documentation, planning and architecture.
Five local edits and five non-engineering requests check when to skip delegation.

| Metric | Target | Measured |
| --- | ---: | ---: |
| Top-1 skill accuracy | ≥ 80% | 100.0% (50/50) |
| Top-3 skill recall | ≥ 90% | 100.0% (50/50) |
| Agent selection accuracy | ≥ 85% | 94.0% (47/50) |
| Chatter and local edits with no match or delegation | 100% | 100.0% (10/10) |
| Mean routing latency | < 50 ms/query | < 5 ms/query (2.35 ms, hardware-dependent) |

For engineering tasks, a hit means at least one expected skill appears within the
first one or three recommendations. Agent selection counts a match on either the
primary agent or the secondary reviewer. All ten bypass cases returned no skills
and stayed with the main agent. Repeat runs produced identical accuracy and
bypass scores.

Timing starts after initialization and covers skill and agent routing for all
50 cases. Warm runs typically finish under 5 ms/query (~2.35 ms on the reference
host), while heavy concurrent CPU load can add a few milliseconds. The benchmark
enforces the four accuracy and bypass thresholds and reports timing separately
because hardware and load vary.

## Estimated token usage

The [token benchmark](../../tools/token_benchmark.py) uses the task
`Debug Java Spring Boot authentication failure with JWT tokens` and estimates one token
per four characters. Savings are relative to loading the full active catalog.

| Mode | Estimated tokens | Savings |
| --- | ---: | ---: |
| A · All 155 active skills | 335,709 | Baseline |
| B · Task and top two recommended skills | 5,079 | 98.49% |
| C · Task and simulated filtered excerpt | 47 | 99.99% |

Mode C uses a fixed excerpt to simulate sandbox retrieval. These estimates measure
prompt size and do not assess the quality of the retrieved content.

## Reproduce locally

Run from the repository root with Python 3.11 or 3.12 and the standard library.
Repeat the routing command five times to compare the range of per-run means.

```bash
python3 tests/benchmark_routing.py
python3 tools/skill_linter.py
./bin/agents-kit doctor --json
./bin/agents-kit agents validate
python3 tools/token_benchmark.py
```
