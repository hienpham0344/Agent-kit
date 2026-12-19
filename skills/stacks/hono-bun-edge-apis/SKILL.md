---
name: hono-bun-edge-apis
description: "Use to build portable Hono edge APIs on Bun, Cloudflare Workers or Node.js. Type RPC clients with hc<AppType>, validate routes with @hono/zod-openapi and wire ContextVariableMap, JWT and rate-limit middleware."
---

# Hono Edge & Multi-Runtime APIs (`hc<AppType>` & Zod-OpenAPI)

## When to Use
- Building low-latency HTTP and RPC APIs running across Bun, Cloudflare Workers, Deno, or Node.js.
- Sharing zero-codegen end-to-end TypeScript types between backend routers and frontend callers via `hc<AppType>`.
- Merging runtime Zod boundary validation with interactive OpenAPI 3.1 generation (`@hono/zod-openapi`).
- Writing Web-Standard (`Request`/`Response`/Web Crypto) auth and rate-limiting middleware free of Node-only globals.

## Architecture & Core Patterns
1. **Method-Chained Routes for `hc<AppType>`**: Hono's TypeScript RPC inference requires chaining `.get(...)`, `.post(...)`, or `.route(...)` directly into an assigned `const app = ...` expression (`export type AppType = typeof app`). Detached imperative statements (`app.get(...)` on separate lines without assignment) erase route types from `AppType`.
2. **Typed `Bindings` & `Variables` (`AppEnv`)**: Parameterize every router and `createMiddleware<AppEnv>` with explicit `Bindings` (Worker env secrets, KV, Hyperdrive, D1) and `Variables` (request-scoped `userId`, `requestId`). Never read `process.env` directly inside Cloudflare Workers handlers; read `c.env`.
3. **Single-Source OpenAPI Contracts**: Use `OpenAPIHono` + `createRoute` from `@hono/zod-openapi` when external consumers require OpenAPI 3.1 docs alongside strict request/response validation.
4. **Zero-Server `app.request()` Testing**: Exercise full middleware, validation, and handler pipelines in memory via `await app.request("/v1/projects", { method: "POST", ... }, mockEnv)` without binding TCP ports.

## Implementation Blueprints

### 1. Typed `AppEnv`, JWT + Rate-Limit Middleware & Chained Zod-OpenAPI Router
```typescript
import { OpenAPIHono, createRoute, z } from "@hono/zod-openapi";
import { createMiddleware } from "hono/factory";
import { HTTPException } from "hono/http-exception";
import { verify } from "hono/jwt";

export type AppEnv = {
  Bindings: {
    JWT_SECRET: string;
    DATABASE_URL: string;
  };
  Variables: {
    userId: string;
    tenantId: string;
    requestId: string;
  };
};

// Optional global ContextVariableMap augmentation for third-party plugins:
declare module "hono" {
  interface ContextVariableMap {
    requestId: string;
  }
}

export const requestContext = createMiddleware<AppEnv>(async (c, next) => {
  const reqId = c.req.header("x-request-id") ?? crypto.randomUUID();
  c.set("requestId", reqId);
  c.header("x-request-id", reqId);
  await next();
});

export const requireJwt = createMiddleware<AppEnv>(async (c, next) => {
  const auth = c.req.header("authorization");
  if (!auth?.startsWith("Bearer ")) {
    throw new HTTPException(401, { message: "Missing Bearer token" });
  }
  try {
    const payload = await verify(auth.slice(7), c.env.JWT_SECRET, "HS256");
    c.set("userId", String(payload.sub));
    c.set("tenantId", String(payload.tid));
    await next();
  } catch {
    throw new HTTPException(401, { message: "Invalid or expired token" });
  }
});

// Edge-compatible fixed-window rate limiter interface (backed by KV/Redis/in-memory)
const buckets = new Map<string, { count: number; resetAt: number }>();
export const rateLimit = (limit: number, windowMs: number) =>
  createMiddleware<AppEnv>(async (c, next) => {
    const key = c.get("tenantId") ?? c.req.header("cf-connecting-ip") ?? "anon";
    const now = Date.now();
    const cur = buckets.get(key);
    if (!cur || now >= cur.resetAt) {
      buckets.set(key, { count: 1, resetAt: now + windowMs });
    } else if (cur.count >= limit) {
      c.header("retry-after", String(Math.ceil((cur.resetAt - now) / 1000)));
      throw new HTTPException(429, { message: "Rate limit exceeded" });
    } else {
      cur.count += 1;
    }
    await next();
  });

const ProjectSchema = z
  .object({
    id: z.string().uuid(),
    name: z.string().min(2).max(80),
    tenantId: z.string(),
  })
  .openapi("Project");

const createProjectRoute = createRoute({
  method: "post",
  path: "/projects",
  request: {
    body: {
      required: true,
      content: { "application/json": { schema: ProjectSchema.pick({ name: true }) } },
    },
  },
  responses: {
    201: {
      description: "Created project",
      content: { "application/json": { schema: ProjectSchema } },
    },
  },
});

const base = new OpenAPIHono<AppEnv>({
  defaultHook: (result, c) => {
    if (!result.success) {
      return c.json({ error: "validation_error", issues: result.error.flatten() }, 422);
    }
  },
});

base.use("*", requestContext);
base.use("/v1/*", requireJwt, rateLimit(120, 60_000));

// CRITICAL: Chain route registrations so `typeof app` preserves full RPC schema!
const v1 = new OpenAPIHono<AppEnv>().openapi(createProjectRoute, async (c) => {
  const { name } = c.req.valid("json");
  return c.json(
    { id: crypto.randomUUID(), name, tenantId: c.get("tenantId") },
    201
  );
});

export const app = base
  .route("/v1", v1)
  .doc31("/openapi.json", { openapi: "3.1.0", info: { title: "Edge API", version: "1.0.0" } });

export type AppType = typeof app;
export default app; // Native Bun & Cloudflare Workers entrypoint
```

### 2. End-to-End Typed RPC Client (`hc<AppType>`) & Node Adapter
```typescript
import { hc } from "hono/client";
import type { AppType } from "./app";

export const apiClient = hc<AppType>("https://api.example.com", {
  headers: () => ({ authorization: `Bearer ${getAccessToken()}` }),
});

async function createNewProject(name: string) {
  const res = await apiClient.v1.projects.$post({ json: { name } });
  if (!res.ok) throw new Error(`API failed: ${res.status}`);
  return await res.json(); // Strongly typed as `{ id: string; name: string; tenantId: string }`
}

function getAccessToken(): string {
  return "";
}
```

## Anti-Patterns to Avoid
- **Unchained `app.get(...)` calls when using `hc<AppType>`**: Mutating `app` without assigning the chained return type leaves `hc<AppType>` with an empty `{}` client schema.
- **Importing Node `crypto`, `fs`, or `Buffer` directly in Edge handlers**: Crashes V8 isolates on Cloudflare Workers unless polyfilled. Prefer Web Standard `crypto.subtle`, `crypto.randomUUID()`, and `Uint8Array`.
- **Reading `process.env.SECRET` inside Cloudflare Workers**: Worker secrets live per-request on `c.env.SECRET`, not global `process.env`.
- **Returning untyped status codes in `@hono/zod-openapi` handlers**: Always pass explicit numeric literal status codes (`return c.json(payload, 201)`) matching `createRoute.responses` so response types check cleanly.

## Verification Commands
```bash
bun x tsc --noEmit
bun test
npx wrangler deploy --dry-run
```
