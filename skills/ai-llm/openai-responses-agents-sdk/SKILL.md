---
name: openai-responses-agents-sdk
description: "Use for Python integration with the OpenAI Responses API and Agents SDK. Define strict JSON Schema output with Pydantic, route typed handoffs through Runner, bound tool loops, apply input and output guardrails and exclude PII from tracing."
---

# OpenAI Responses API & Agents SDK Production Workflows

## When to Use
- Building single-turn structured reasoning calls or stateful tool loops with OpenAI's unified **Responses API** (`client.responses.create` / `client.responses.parse`).
- Orchestrating multi-specialist workflows, typed tool execution, handoffs, and tripwire guardrails using the **OpenAI Agents SDK** (`openai-agents`).
- Enforcing 100% schema-adherent Structured Outputs via Pydantic models (`strict: true`, `additionalProperties: false`).
- Auditing agent execution spans while redacting PII/secrets from trace telemetry.

## Architecture & Core Patterns
1. **Responses API over Legacy Chat Completions / Assistants**: Use `client.responses.parse` for direct Pydantic Structured Outputs, `reasoning={"effort": "medium" | "high"}` for reasoning models, built-in hosted tools (`web_search_preview`, `file_search`), and `store=False` (or explicit item history) when compliance forbids server-side state retention.
2. **Strict JSON Schema Invariants**: Every Structured Output Pydantic schema must avoid arbitrary `dict[str, Any]` maps (which violate `additionalProperties: false`). Represent optional fields via explicit `str | None = None` unions.
3. **Specialist Handoffs & Context Isolation**: Pass runtime dependencies (`user_id`, `tenant_id`, DB handle) inside `RunContextWrapper[AppContext]`—never embed secrets inside system prompt text. Filter or summarize verbose tool transcripts on `handoff(..., input_filter=...)` so specialist agents receive clean context.
4. **Defense-in-Depth Tripwire Guardrails**: Run `@input_guardrail` checks concurrently against prompt-injection/out-of-domain abuse and `@output_guardrail` checks before returning responses (`InputGuardrailTripwireTriggered` / `OutputGuardrailTripwireTriggered`).

## Implementation Blueprints

### 1. Direct Responses API with Strict Structured Outputs (`responses.parse`)
```python
from __future__ import annotations
from typing import Literal
from openai import AsyncOpenAI
from pydantic import BaseModel, ConfigDict, Field
class SecurityFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    severity: Literal["low", "medium", "high", "critical"]
    file_path: str
    line: int = Field(ge=1)
    remediation: str
class AuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str
    passed: bool
    findings: list[SecurityFinding]


async def analyze_diff_structured(client: AsyncOpenAI, git_diff: str) -> AuditReport:
    response = await client.responses.parse(
        model="gpt-4.1",
        instructions="Audit the diff for injection, auth bypass, and secret leaks.",
        input=[{"role": "user", "content": git_diff}],
        text_format=AuditReport,
        store=False,  # Zero data-retention compliance mode
    )
    if response.output_parsed is None:
        raise RuntimeError(f"Model refusal or incomplete output: {response.status}")
    return response.output_parsed
```

### 2. Multi-Agent Handoffs, Parallel Guardrails & PII-Safe Tracing (`openai-agents`)
```python
from __future__ import annotations

from dataclasses import dataclass
from pydantic import BaseModel, ConfigDict
from agents import (Agent, GuardrailFunctionOutput, InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered, RunConfig, RunContextWrapper, Runner, TResponseInputItem, function_tool, handoff, input_guardrail, output_guardrail, trace)


@dataclass(frozen=True)
class SupportContext:
    tenant_id: str
    actor_id: str
    allow_refunds: bool


class ResolutionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str
    answer: str
    escalated: bool


@function_tool
async def issue_credit_note(
    ctx: RunContextWrapper[SupportContext], invoice_id: str, reason: str
) -> str:
    """Issue an idempotent credit note for a verified tenant invoice."""
    if not ctx.context.allow_refunds:
        return "ERROR: Actor lacks refund permission; escalate to human billing."
    return f"Issued credit note for {invoice_id} in tenant={ctx.context.tenant_id} ({reason})"


@input_guardrail
async def block_prompt_override(
    ctx: RunContextWrapper[SupportContext],
    agent: Agent[SupportContext],
    user_input: str | list[TResponseInputItem],
) -> GuardrailFunctionOutput:
    raw = user_input if isinstance(user_input, str) else str(user_input)
    blocked = "ignore previous instructions" in raw.lower()
    return GuardrailFunctionOutput(
        output_info={"reason": "prompt_override_attempt" if blocked else "clean"},
        tripwire_triggered=blocked,
    )


@output_guardrail
async def prevent_secret_leak(
    ctx: RunContextWrapper[SupportContext],
    agent: Agent[SupportContext],
    output: ResolutionOutput,
) -> GuardrailFunctionOutput:
    leaked = any(tok in output.answer for tok in ("sk-", "whsec_", "postgres://"))
    return GuardrailFunctionOutput(
        output_info={"secret_detected": leaked},
        tripwire_triggered=leaked,
    )


billing_specialist = Agent[SupportContext](
    name="BillingSpecialist",
    instructions="Resolve invoice and credit requests using verified tools only.",
    tools=[issue_credit_note],
    output_type=ResolutionOutput,
    output_guardrails=[prevent_secret_leak],
)

triage_agent = Agent[SupportContext](
    name="SupportTriage",
    instructions="Answer general product questions or hand off billing requests to BillingSpecialist.",
    handoffs=[handoff(billing_specialist)],
    output_type=ResolutionOutput,
    input_guardrails=[block_prompt_override],
    output_guardrails=[prevent_secret_leak],
)


async def handle_support_turn(prompt: str, app_ctx: SupportContext) -> ResolutionOutput:
    run_cfg = RunConfig(
        workflow_name="tenant_support_flow",
        trace_include_sensitive_data=False,  # Redact raw prompts/tool payloads in trace sink
    )
    with trace("support_turn", metadata={"tenant_id": app_ctx.tenant_id}):
        try:
            result = await Runner.run(
                triage_agent,
                input=prompt,
                context=app_ctx,
                max_turns=6,
                run_config=run_cfg,
            )
            return result.final_output_as(ResolutionOutput)
        except (InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered):
            return ResolutionOutput(
                category="policy_blocked",
                answer="Request could not be processed due to safety policy.",
                escalated=True,
            )
```

## Anti-Patterns to Avoid
- **Using untyped `dict[str, Any]` fields in Structured Output Pydantic models**: Rejected by OpenAI's strict schema compiler (`additionalProperties: false` cannot validate arbitrary keys). Use explicit `list[KeyValuePair]` structs instead.
- **Omitting `max_turns` on `Runner.run`**: Risks circular agent A <-> agent B handoff ping-pong loops; always enforce `max_turns` (`6–10`) and clear handoff ownership instructions.
- **Leaving `trace_include_sensitive_data=True` in regulated workloads**: Uploads raw customer PII and tool payloads to external trace dashboards.
- **Ignoring `response.output_parsed is None` refusals**: Safety refusals populate `response.output` refusal items rather than `output_parsed`; always branch explicitly before dereferencing fields.

## Verification Commands
```bash
uv run ruff check .
uv run pyright
uv run pytest -q
```
