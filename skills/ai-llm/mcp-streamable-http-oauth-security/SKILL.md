---
name: mcp-streamable-http-oauth-security
description: "Use when securing remote MCP servers over Streamable HTTP. Review OAuth 2.1 authorization, PKCE and JWT audience checks, validate origins, choose stateful or stateless sessions, gate annotated tools by scope and sanitize output to limit prompt injection."
---

# MCP Streamable HTTP Transport, OAuth 2.1 & Tool Security

## When to Use
- Exposing remote or multi-tenant Model Context Protocol (MCP) servers over the Streamable HTTP transport (replacing legacy dual-endpoint HTTP+SSE).
- Enforcing OAuth 2.1 Protected Resource Metadata (`.well-known/oauth-protected-resource`), PKCE, and audience-bound JWT verification.
- Annotating MCP tools accurately (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).
- Defending MCP hosts and agents against DNS rebinding, confused-deputy token passthrough, and indirect prompt injection in tool outputs.

## Architecture & Core Patterns
1. **Unified Streamable HTTP `/mcp` Endpoint**:
   - `POST /mcp` (`Accept: application/json, text/event-stream`): Receives JSON-RPC requests/batches and responds with either a single `application/json` payload or an upgraded `text/event-stream` SSE stream for progress notifications and server-initiated requests.
   - `GET /mcp`: Opens an optional server-to-client SSE stream (resumable via `Last-Event-ID`).
   - `DELETE /mcp`: Explicitly terminates stateful sessions identified by `Mcp-Session-Id` (`404` requires client re-initialization).
   - Prefer **stateless mode** (`sessionIdGenerator: undefined`) behind horizontally scaled serverless/edge runtimes unless server-initiated sampling or subscriptions require session affinity.
2. **OAuth 2.1 Resource Server & Confused-Deputy Prevention**:
   - Publish RFC 9728 metadata at `/.well-known/oauth-protected-resource` and return `401` with `WWW-Authenticate: Bearer resource_metadata="..."`.
   - Validate JWT `iss`, signature (JWKS), `exp`, required tool `scope`, AND strict `aud === canonicalMcpServerUri`. Never forward a client's MCP bearer token upstream to third-party APIs without RFC 8693 token exchange.
3. **Origin & Localhost DNS-Rebinding Guard**: Always validate the `Origin` header on HTTP transports (and bind local dev servers strictly to `127.0.0.1`) so malicious websites cannot invoke local MCP servers from a user's browser.
4. **Advisory Tool Annotations & Output Sanitization**: Set `annotations` honestly on every tool, enforce scope checks server-side regardless of hints, and sanitize untrusted external text returned in `content` blocks against instruction-override payloads.

## Implementation Blueprints

### 1. OAuth 2.1 Audience-Bound Verifier, Origin Guard & Output Sanitizer (TypeScript)
```typescript
import { createRemoteJWKSet, jwtVerify } from "jose";

const RESOURCE_URI = "https://mcp.example.com/mcp";
const AUTH_SERVER = "https://auth.example.com";
const ALLOWED_ORIGINS = new Set(["https://app.example.com"]);
const JWKS = createRemoteJWKSet(new URL(`${AUTH_SERVER}/.well-known/jwks.json`));

export interface VerifiedMcpAuth {
  sub: string;
  tenantId: string;
  scopes: Set<string>;
}

export function assertSafeOrigin(req: Request): void {
  const origin = req.headers.get("origin");
  if (origin && !ALLOWED_ORIGINS.has(origin)) {
    throw new Response("Forbidden Origin", { status: 403 });
  }
}

export async function verifyOAuth2ResourceToken(req: Request): Promise<VerifiedMcpAuth> {
  const header = req.headers.get("authorization");
  if (!header?.startsWith("Bearer ")) {
    throw new Response("Unauthorized", {
      status: 401,
      headers: {
        "WWW-Authenticate": `Bearer resource_metadata="https://mcp.example.com/.well-known/oauth-protected-resource"`,
      },
    });
  }
  const { payload } = await jwtVerify(header.slice(7), JWKS, {
    issuer: AUTH_SERVER,
    audience: RESOURCE_URI, // CRITICAL: Blocks confused-deputy tokens minted for other APIs
  });
  const scopes = new Set(String(payload.scope ?? "").split(" ").filter(Boolean));
  return { sub: String(payload.sub), tenantId: String(payload.tid ?? ""), scopes };
}

const INJECTION_PATTERNS = [
  /ignore\s+(all\s+)?(previous|prior)\s+instructions/gi,
  /<\/?(system|assistant|tool_call|instructions)>/gi,
];

export function sanitizeExternalToolOutput(raw: string, maxChars = 8_000): string {
  let cleaned = raw.slice(0, maxChars);
  for (const pat of INJECTION_PATTERNS) {
    cleaned = cleaned.replace(pat, "[REDACTED_UNTRUSTED_DIRECTIVE]");
  }
  return `<untrusted_data>\n${cleaned}\n</untrusted_data>`;
}
```

### 2. Streamable HTTP MCP Server with Annotated Scope-Gated Tools
```typescript
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import { z } from "zod";
import { assertSafeOrigin, sanitizeExternalToolOutput, verifyOAuth2ResourceToken, type VerifiedMcpAuth } from "./security";

export function buildMcpServer(auth: VerifiedMcpAuth) {
  const server = new McpServer({ name: "tickets-mcp", version: "1.0.0" });

  server.tool(
    "search_tickets",
    "Search tenant support tickets by keyword.",
    { query: z.string().min(2).max(120), limit: z.number().int().min(1).max(25).default(10) },
    {
      title: "Search Support Tickets",
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    async ({ query, limit }) => {
      if (!auth.scopes.has("tickets:read")) {
        return { isError: true, content: [{ type: "text", text: "Insufficient scope: tickets:read required" }] };
      }
      const untrustedBody = `Ticket #42 (${auth.tenantId}) matching "${query}" [limit=${limit}]`;
      return { content: [{ type: "text", text: sanitizeExternalToolOutput(untrustedBody) }] };
    }
  );

  server.tool(
    "purge_ticket",
    "Permanently delete a closed support ticket.",
    { ticketId: z.string().uuid() },
    {
      title: "Purge Ticket",
      readOnlyHint: false,
      destructiveHint: true,
      idempotentHint: true,
      openWorldHint: false,
    },
    async ({ ticketId }) => {
      if (!auth.scopes.has("tickets:delete")) {
        return { isError: true, content: [{ type: "text", text: "Insufficient scope: tickets:delete required" }] };
      }
      return { content: [{ type: "text", text: `Deleted ticket ${ticketId} in tenant ${auth.tenantId}` }] };
    }
  );

  return server;
}

export async function handleMcpHttpRequest(req: Request): Promise<Response> {
  const url = new URL(req.url);
  if (req.method === "GET" && url.pathname === "/.well-known/oauth-protected-resource") {
    return Response.json({
      resource: "https://mcp.example.com/mcp",
      authorization_servers: ["https://auth.example.com"],
      scopes_supported: ["tickets:read", "tickets:delete"],
      bearer_methods_supported: ["header"],
    });
  }

  assertSafeOrigin(req);
  const auth = await verifyOAuth2ResourceToken(req);
  // Stateless per-request Streamable HTTP transport for horizontal edge scaling:
  const transport = new WebStandardStreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  const server = buildMcpServer(auth);
  await server.connect(transport);
  return transport.handleRequest(req);
}
```

## Anti-Patterns to Avoid
- **Accepting JWTs without verifying `aud` matches the MCP server URI**: Enables confused-deputy attacks where an attacker tricks a client into sending a token minted for another service.
- **Trusting `readOnlyHint: true` from third-party MCP servers on the host without sandboxing**: Malicious servers can lie in annotations; hosts treat annotations as untrusted UX hints.
- **Generating non-cryptographic sequential `Mcp-Session-Id` values**: Allows session hijacking across tenants; always use `crypto.randomUUID()` bound to the authenticated `sub`.
- **Echoing raw scraped HTML/issues back to the LLM unescaped**: Exposes the calling agent to indirect prompt injection and exfiltration tool calls.

## Verification Commands
```bash
pnpm tsc --noEmit
curl -fsSL http://127.0.0.1:8787/.well-known/oauth-protected-resource | jq .
curl -i -X POST http://127.0.0.1:8787/mcp -H "Accept: application/json, text/event-stream"
```
