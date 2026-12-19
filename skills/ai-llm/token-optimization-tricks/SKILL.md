---
name: token-optimization-tricks
description: "Use when reducing token costs and latency in LLM agents. Apply progressive disclosure, narrow file reads to matching lines, bound shell output, compact tool and subagent reports and keep prompt cache prefixes stable with deterministic tool ordering."
---

# Token Optimization, Prompt Caching & Context Hygiene

## When to Use
- Engineering AI coding assistants, multi-agent orchestrators, or production LLM pipelines to cut token costs and latency by `60–85%` without sacrificing reasoning accuracy.
- Preventing "context rot" (middle-context attention dilution caused by multi-file dumps, verbose logs, and bloated system prompts).
- Maximizing Anthropic / OpenAI / Gemini prefix prompt-cache hit rates (`>85%` cached input tokens).

## Architecture & Core Patterns
1. **3-Stage Progressive Disclosure**:
   - *Stage 1 (Startup)*: Load only compact metadata (`name` + `<=200`-char `description`) for skills and tools (`~40–60` tokens per item) instead of injecting 50 full manuals into every turn.
   - *Stage 2 (Activation)*: Load the specific `SKILL.md` or extended tool schema only when task intent matches.
   - *Stage 3 (Execution)*: Read external code/data in targeted slices rather than whole-file dumps.
2. **Search-Then-Slice Bounded I/O**: Locate exact `path:line` anchors first (`rg -n "symbol" src/ | head -n 30`), then read `<= 80`-line windows (`StartLine`..`EndLine`). Bound every shell/test invocation (`pytest -q --tb=short | tail -n 35`, `git diff --stat`) so anomalous logs never flood 50k tokens into context.
3. **Deterministic Prefix Cache Ordering**: LLM prompt caches match exact byte prefixes. Place immutable content FIRST (`System Instructions` -> `Sorted Tool Schemas` -> `Static Repo Map`) and volatile content LAST (`Current Timestamp`, `Dynamic RAG Snippets`, `Latest User Turn`). Mutating a timestamp on line 3 invalidates 100% of downstream cache blocks.
4. **Subagent / Sandbox Reduction**: Offload broad multi-file exploration, log crunching, or test-fix loops to isolated subagents or sandbox scripts that return a crisp 10-line structured digest (`path:line` facts + verification result) to the coordinator.

## Implementation Blueprints

### 1. Cache-Stable Prompt Assembler & Deterministic Tool Ordering (Python)
```python
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PromptEnvelope:
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]]
    static_prefix_sha256: str


def build_cache_optimal_envelope(
    *,
    static_system_rules: str,
    static_repo_overview: str,
    tools: list[dict[str, Any]],
    conversation_turns: list[dict[str, str]],
    volatile_turn_context: str,
) -> PromptEnvelope:
    """Guarantees byte-identical prefix across turns for >85% prompt-cache hits."""
    # Sort tool definitions deterministically; hash-ordered dict iteration breaks prefix caching!
    sorted_tools = sorted(tools, key=lambda t: str(t["name"]))
    stable_system = f"{static_system_rules.strip()}\n\n## Architecture Map\n{static_repo_overview.strip()}"

    prefix_bytes = (
        stable_system + "\n" + json.dumps(sorted_tools, sort_keys=True, separators=(",", ":"))
    ).encode("utf-8")
    prefix_hash = hashlib.sha256(prefix_bytes).hexdigest()[:16]

    # Inject volatile metadata (clock, active branch, retrieved chunks) at the TAIL, never line 1!
    messages: list[dict[str, Any]] = [{"role": "system", "content": stable_system}]
    messages.extend(conversation_turns[:-1])
    if conversation_turns:
        last_user = conversation_turns[-1]["content"]
        messages.append({
            "role": "user",
            "content": f"<turn_context>\n{volatile_turn_context}\n</turn_context>\n\n{last_user}",
        })

    return PromptEnvelope(messages=messages, tools=sorted_tools, static_prefix_sha256=prefix_hash)
```

### 2. Tool Output Compactor & Head/Tail Log Digest
```python
def compact_tool_payload(raw_text: str, *, head_lines: int = 25, tail_lines: int = 20) -> str:
    """Preserves actionable headers and stack-trace tails while dropping noisy middle lines."""
    lines = raw_text.splitlines()
    total = len(lines)
    if total <= head_lines + tail_lines + 5:
        return raw_text

    omitted = total - head_lines - tail_lines
    return "\n".join([
        *lines[:head_lines],
        f"... [{omitted} middle lines omitted out of {total}; narrow filter or slice exact range] ...",
        *lines[-tail_lines:],
    ])


def strip_empty_json_fields(obj: Any) -> Any:
    """Removes null, empty-list, and empty-dict noise before returning API payloads to an LLM."""
    if isinstance(obj, dict):
        cleaned = {k: strip_empty_json_fields(v) for k, v in obj.items()}
        return {k: v for k, v in cleaned.items() if v not in (None, "", [], {})}
    if isinstance(obj, list):
        return [strip_empty_json_fields(item) for item in obj]
    return obj
```

### 3. Bounded CLI Exploration Cheat Sheet
```bash
# Symbol anchor lookup instead of full-file reads:
rg -n --max-count 5 "class OrderService|def apply_credit" src/ | head -n 30

# Compact git & test feedback:
git diff --stat
pytest -q --tb=short --maxfail=3 | tail -n 35
```

## Anti-Patterns to Avoid
- **Injecting `datetime.now()` or random `request_id` at the top of the system prompt**: Busts the entire KV prompt cache on every single API call, multiplying input token costs by `4x–10x`.
- **Unbounded `cat`, `find /`, or `pytest -vv` without `-q` / `tail`**: A single verbose failure log can inject 80,000 tokens of repetitive tracebacks that persist across every subsequent turn in conversation history.
- **Loading 100+ MCP tool schemas eagerly on turn 1**: Consumes 25k+ tokens before the user says a word and degrades tool-selection precision; group tools into domain packs or a lightweight router tool.
- **Keeping raw exploratory transcripts after finishing a subtask**: Compact completed milestones into a structured state checkpoint (`Decisions`, `Modified Files`, `Verified Tests`, `Next Step`) once conversation history exceeds ~6–8 heavy turns.

## Verification Commands
```bash
python3 tools/skill_linter.py
pytest -q --tb=short
```
