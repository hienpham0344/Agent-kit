---
name: vercel-ai-sdk-streaming-agents
description: "Use to build streaming chat and multi-step agents with the Vercel AI SDK. Bound streamText tool loops with stopWhen and stepCountIs, validate generateObject schemas, render useChat message parts and handle provider failures."
---

# Vercel AI SDK Streaming Agents & Structured Tool Loops

## When to Use
- Building low-latency streaming chat UIs and bounded multi-step tool-calling agents on TypeScript/Next.js/Hono with the Vercel AI SDK (`ai`, `@ai-sdk/react`).
- Extracting deterministic Zod-validated data via `generateObject` / `streamObject`.
- Rendering interleaved reasoning traces, tool call states, and markdown chunks via typed `message.parts` in `useChat`.
- Routing requests across model providers (`@ai-sdk/openai`, `@ai-sdk/anthropic`, `@ai-sdk/google`) with automatic fallback and cancellation propagation.

## Architecture & Core Patterns
1. **Bounded Server Tool Loops (`stopWhen: stepCountIs(n)`)**: Multi-step agent loops in `streamText` MUST set a deterministic termination ceiling (`stopWhen: stepCountIs(5)`) and propagate `abortSignal: req.signal` so disconnected clients immediately halt downstream LLM and tool calls.
2. **Context-Injected Tool Closures**: Construct `tools` inside a factory function receiving server-verified `{ userId, tenantId }`. Never expose `tenantId` or credentials as LLM-populated Zod parameters.
3. **Parts-First UI Rendering (`message.parts`)**: Modern AI SDK messages emit ordered `parts` (`text`, `reasoning`, `tool-invocation`, `source`). Render `message.parts` directly instead of legacy flat `message.content` strings so multi-step tool progress and partial results stream seamlessly.
4. **Provider Registry & Resilient Fallbacks**: Centralize model aliases via `customProvider` and wrap transient `429`/`5xx` provider errors with a bounded fallback call to a secondary model.

## Implementation Blueprints

### 1. Multi-Step `streamText` Agent Route with Provider Fallback & Telemetry
```typescript
import { anthropic } from "@ai-sdk/anthropic";
import { openai } from "@ai-sdk/openai";
import { customProvider, generateObject, stepCountIs, streamText, tool, type UIMessage } from "ai";
import { z } from "zod";
export const registry = customProvider({
  languageModels: {
    primary: anthropic("claude-sonnet-4-20250514"),
    fallback: openai("gpt-4.1"),
    classifier: openai("gpt-4.1-mini"),
  },
});
function buildTenantTools(ctx: { tenantId: string; signal: AbortSignal }) {
  return {
    lookupInvoice: tool({
      description: "Fetch invoice status and line-item total by invoice ID for the active workspace.",
      parameters: z.object({
        invoiceId: z.string().regex(/^inv_[a-zA-Z0-9]+$/, "Expected inv_* identifier"),
      }),
      execute: async ({ invoiceId }) => {
        if (ctx.signal.aborted) throw new Error("Request aborted");
        return { invoiceId, tenantId: ctx.tenantId, status: "paid", amountCents: 14900 };
      },
    }),
  };
}
export async function classifyIntent(prompt: string, signal?: AbortSignal) {
  const { object } = await generateObject({
    model: registry.languageModel("classifier"),
    abortSignal: signal,
    schema: z.object({
      category: z.enum(["billing", "technical", "general"]),
      urgency: z.enum(["low", "medium", "high"]),
    }),
    prompt: `Classify support request:\n${prompt}`,
  });
  return object;
}
export async function POST(req: Request): Promise<Response> {
  const { messages } = (await req.json()) as { messages: UIMessage[] };
  const tenantId = req.headers.get("x-tenant-id") ?? "tenant_demo";
  const tools = buildTenantTools({ tenantId, signal: req.signal });
  const runStream = (modelId: "primary" | "fallback") =>
    streamText({
      model: registry.languageModel(modelId),
      system: "Answer concisely using verified tool outputs. Never invent invoice amounts.",
      messages,
      tools,
      stopWhen: stepCountIs(5),
      abortSignal: req.signal,
      onStepFinish({ stepType, toolCalls, usage }) {
        console.info(
          JSON.stringify({
            event: "ai_step_finish",
            modelId,
            stepType,
            tools: toolCalls.map((t) => t.toolName),
            totalTokens: usage.totalTokens,
          })
        );
      },
    });
  try {
    return runStream("primary").toDataStreamResponse();
  } catch (err) {
    console.warn("Primary provider failed before stream start, falling back:", err);
    return runStream("fallback").toDataStreamResponse();
  }
}
```

### 2. Typed `useChat` Client Rendering `message.parts`
```tsx
"use client";
import { useChat } from "@ai-sdk/react";

export function BillingAgentChat() {
  const { messages, input, handleInputChange, handleSubmit, status, stop, error } = useChat({
    api: "/api/chat",
    maxSteps: 5,
  });

  return (
    <section aria-label="Billing Assistant">
      <div>
        {messages.map((msg) => (
          <article key={msg.id} data-role={msg.role}>
            {msg.parts.map((part, idx) => {
              if (part.type === "text") {
                return <p key={idx}>{part.text}</p>;
              }
              if (part.type === "reasoning") {
                return (
                  <details key={idx}>
                    <summary>Reasoning</summary>
                    <pre>{part.reasoning}</pre>
                  </details>
                );
              }
              if (part.type === "tool-invocation") {
                const inv = part.toolInvocation;
                return (
                  <div key={inv.toolCallId} role="status">
                    {inv.state === "result"
                      ? `Verified ${inv.toolName}: ${JSON.stringify(inv.result)}`
                      : `Running ${inv.toolName}...`}
                  </div>
                );
              }
              return null;
            })}
          </article>
        ))}
      </div>

      {error && <p role="alert">Stream error: {error.message}</p>}

      <form onSubmit={handleSubmit}>
        <input value={input} onChange={handleInputChange} aria-label="Invoice question" />
        {status === "streaming" || status === "submitted" ? (
          <button type="button" onClick={() => stop()}>
            Stop
          </button>
        ) : (
          <button type="submit">Send</button>
        )}
      </form>
    </section>
  );
}
```

## Anti-Patterns to Avoid
- **Omitting `stopWhen: stepCountIs(n)` on tool-enabled `streamText`**: Allows a confused model to call the same failing tool indefinitely, burning quota and timing out serverless functions.
- **Parsing JSON via regex on `generateText` instead of `generateObject`**: Fragile under markdown code fences and partial refusals; `generateObject` enforces provider-native structured JSON schemas.
- **Ignoring `req.signal` (`abortSignal`)**: Clicking `stop()` in `useChat` closes the browser stream, but without `abortSignal: req.signal` the backend keeps generating tokens and executing mutating tools.
- **Passing `tenantId` or `userId` inside `tool({ parameters })`**: Exposes horizontal privilege escalation (IDOR) via prompt injection. Always bind identity from server auth context.

## Verification Commands
```bash
pnpm tsc --noEmit
pnpm vitest run
curl -N -X POST http://localhost:3000/api/chat -H "Content-Type: application/json" -d '{"messages":[{"id":"1","role":"user","content":"Check inv_101","parts":[{"type":"text","text":"Check inv_101"}]}]}'
```
