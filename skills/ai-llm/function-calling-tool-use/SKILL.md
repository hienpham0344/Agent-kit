---
name: function-calling-tool-use
description: "Use when designing LLM function calling schemas or a Python tool dispatcher. Validate arguments with strict Pydantic v2 models, inject tenant auth from trusted context, and enforce timeouts, idempotency keys, output limits and structured error envelopes for retries."
---

# Resilient Function Calling & Tool Use Architecture

## When to Use
- Designing tool registries and execution dispatchers for LLM agents interacting with databases, SaaS APIs, or local runtimes.
- Enforcing strict argument validation (`Pydantic v2` / JSON Schema `strict: true`) and deterministic self-healing error feedback.
- Preventing horizontal privilege escalation (IDOR), SSRF, unbounded output payloads, and duplicate side effects on mutating tool calls.

## Architecture & Core Patterns
1. **Context-Injected Identity (Zero Trust on LLM Arguments)**: NEVER include `user_id`, `tenant_id`, `role`, or API tokens inside the tool schema visible to the LLM. Inject authenticated execution context directly inside the server dispatcher so prompt injection cannot cross tenant boundaries.
2. **Narrow, Self-Documenting Schemas**: Use `ConfigDict(extra="forbid", strict=True)`, `Literal[...]` enums instead of free-form strings, and bounded numeric/length constraints (`Field(ge=1, le=50)`). Keep tool counts per turn lean (`<= 15` focused tools) to prevent tool-selection degradation.
3. **Structured Self-Healing Error Envelopes + Retry Budget**: When the model emits invalid arguments or hits a recoverable business constraint, catch `ValidationError` / domain errors and return a compact `{ "ok": false, "error_code": "...", "fix_hint": "..." }` tool result rather than crashing the turn—capped by a per-turn retry budget (`max_consecutive_errors = 2`).
4. **Output Truncation & Idempotent Mutations**: Enforce wall-clock timeouts (`asyncio.wait_for`), cap serialized tool payloads (`<= 8 KB` with explicit truncation metadata), and attach deterministic idempotency keys on state-changing tools.

## Implementation Blueprints

### 1. Strict Tool Schemas & Context-Bound Registry
```python
from __future__ import annotations
import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
@dataclass(frozen=True)
class ToolAuthContext:
    tenant_id: str
    actor_id: str
    request_id: str
class ListOrdersArgs(BaseModel):
    """Fetch paginated orders belonging to the caller's authenticated workspace."""
    model_config = ConfigDict(extra="forbid", strict=True)
    status: Literal["pending", "paid", "refunded"] = Field(
        description="Filter orders by lifecycle state."
    )
    limit: int = Field(default=10, ge=1, le=50, description="Max rows returned (1..50).")
class RefundOrderArgs(BaseModel):
    """Issue an idempotent refund for a paid order in the caller's workspace."""
    model_config = ConfigDict(extra="forbid", strict=True)
    order_id: str = Field(pattern=r"^ord_[a-zA-Z0-9]{6,24}$", description="Order ID (ord_*).")
    reason: Literal["duplicate", "fraudulent", "requested_by_customer"]
```

### 2. Resilient Async Tool Dispatcher (Timeouts, Self-Healing & Output Cap)
```python
@dataclass(frozen=True)
class RegisteredTool:
    name: str
    schema: type[BaseModel]
    mutating: bool
    timeout_seconds: float
    handler: Callable[[BaseModel, ToolAuthContext], Awaitable[dict[str, Any]]]
class SafeToolDispatcher:
    def __init__(self, tools: list[RegisteredTool], max_output_chars: int = 8_000) -> None:
        self._tools = {t.name: t for t in tools}
        self._max_chars = max_output_chars
        self._error_counts: dict[str, int] = {}
    def export_strict_json_schemas(self) -> list[dict[str, Any]]:
        specs: list[dict[str, Any]] = []
        for tool in self._tools.values():
            raw_schema = tool.schema.model_json_schema()
            raw_schema["additionalProperties"] = False
            specs.append({
                "type": "function",
                "name": tool.name,
                "description": (tool.schema.__doc__ or "").strip(),
                "strict": True,
                "parameters": raw_schema,
            })
        return specs
    async def dispatch(
        self,
        *,
        tool_name: str,
        raw_arguments: str | dict[str, Any],
        call_id: str,
        ctx: ToolAuthContext,
    ) -> dict[str, Any]:
        spec = self._tools.get(tool_name)
        if spec is None:
            return self._err(tool_name, "unknown_tool", f"Valid tools: {sorted(self._tools)}")

        if self._error_counts.get(tool_name, 0) >= 2:
            return {
                "ok": False,
                "call_id": call_id,
                "error_code": "retry_budget_exhausted",
                "retryable": False,
                "fix_hint": f"Stop calling {tool_name} and report the blocker to the user.",
            }

        try:
            parsed_dict = (
                json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
            )
            validated = spec.schema.model_validate(parsed_dict)
        except (json.JSONDecodeError, ValidationError) as exc:
            return self._err(
                tool_name,
                "invalid_arguments",
                f"Fix arguments to match schema: {exc}",
                call_id=call_id,
            )

        try:
            data = await asyncio.wait_for(
                spec.handler(validated, ctx), timeout=spec.timeout_seconds
            )
            self._error_counts[tool_name] = 0
            serialized = json.dumps({"ok": True, "call_id": call_id, "data": data})
            if len(serialized) > self._max_chars:
                return {
                    "ok": True,
                    "call_id": call_id,
                    "truncated": True,
                    "preview": serialized[: self._max_chars],
                    "fix_hint": "Narrow `limit` or filters to retrieve fewer rows.",
                }
            return {"ok": True, "call_id": call_id, "data": data}
        except TimeoutError:
            return self._err(
                tool_name, "tool_timeout", "Upstream timed out; retry with smaller limit.", call_id
            )
        except Exception as exc:
            return self._err(tool_name, "execution_error", str(exc), call_id)

    def _err(
        self, tool_name: str, code: str, hint: str, call_id: str = ""
    ) -> dict[str, Any]:
        self._error_counts[tool_name] = self._error_counts.get(tool_name, 0) + 1
        return {
            "ok": False,
            "call_id": call_id,
            "error_code": code,
            "retryable": self._error_counts[tool_name] < 2,
            "fix_hint": hint,
        }
```

## Anti-Patterns to Avoid
- **Exposing `sql_query: str` or `shell_cmd: str` directly to untrusted user-facing LLMs**: Bypasses parameterization; expose narrow domain verbs (`list_orders`, `refund_order`) backed by parameterized ORM queries instead.
- **Letting the LLM pass `tenant_id` in tool parameters**: Any prompt injection immediately reads or mutates another customer's records.
- **Returning 200 KB raw API dumps into conversation history**: Exhausts the context window in one turn and degrades reasoning accuracy; always bound `limit` and truncate oversized responses.
- **Raising unhandled Python/Node exceptions on invalid LLM arguments**: Terminates the entire user request instead of letting the model self-correct on the next step.

## Verification Commands
```bash
uv run ruff check .
uv run pyright
uv run pytest -q
```
