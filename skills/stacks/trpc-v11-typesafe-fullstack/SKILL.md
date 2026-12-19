---
name: trpc-v11-typesafe-fullstack
description: "Use to build end-to-end typesafe tRPC v11 APIs with superjson, auth middleware and TRPCError mapping. Integrate TanStack Query v5 with createTRPCOptionsProxy for React Server Component prefetching and hydration."
---

# tRPC v11 + TanStack Query v5 Typesafe Fullstack Architecture

## When to Use
- Building full-stack TypeScript monorepos or Next.js App Router apps sharing domain contracts across server and client with zero REST/GraphQL codegen.
- Integrating tRPC v11 native `queryOptions()` / `mutationOptions()` factories with TanStack Query v5.
- Streaming React Server Components (RSC) prefetched data into client `useSuspenseQuery` components via `createTRPCOptionsProxy` and `HydrationBoundary`.
- Enforcing composable auth, tenant isolation, rate limiting, and sanitized `TRPCError` boundaries.

## Architecture & Core Patterns
1. **Thin Routers, Pure Domain Services**: tRPC procedures validate inputs via Zod, enforce auth/rate-limit middleware, invoke pure application use cases, and translate domain errors into `TRPCError` codes—never embed raw ORM queries inside router files.
2. **Native TanStack Query v5 Options Proxy**: Prefer `@trpc/tanstack-react-query` (`createTRPCOptionsProxy` / `useTRPC`) over legacy v10 wrapper hooks (`trpc.post.byId.useQuery`) so procedures compose natively with standard `useQuery`, `useSuspenseQuery`, `queryClient.invalidateQueries`, and `prefetchQuery`.
3. **Request-Scoped RSC QueryClient**: Wrap `makeQueryClient` in React `cache()` on the server so every RSC in a single render pass shares one isolated `QueryClient` without leaking cache state across concurrent users.
4. **Explicit `TRPCError` Translation**: Catch expected domain errors (`NotFoundError`, `ConflictError`, `QuotaExceededError`) in a shared error-mapping middleware; scrub unexpected database exceptions into generic `INTERNAL_SERVER_ERROR` logs.

## Implementation Blueprints

### 1. `initTRPC`, Zod Error Formatting, Auth/Rate-Limit Middleware & Error Mapper
```typescript
import { initTRPC, TRPCError } from "@trpc/server";
import superjson from "superjson";
import { z, ZodError } from "zod";

export interface SessionUser {
  id: string;
  tenantId: string;
  role: "member" | "admin";
}

export interface TRPCContext {
  user: SessionUser | null;
  ip: string;
  requestId: string;
}

export class DomainNotFoundError extends Error {}
export class DomainConflictError extends Error {}

const t = initTRPC.context<TRPCContext>().create({
  transformer: superjson,
  errorFormatter({ shape, error }) {
    return {
      ...shape,
      data: {
        ...shape.data,
        requestId: error.cause instanceof Error ? undefined : undefined,
        zodError: error.cause instanceof ZodError ? error.cause.flatten() : null,
      },
    };
  },
});

const mapDomainErrors = t.middleware(async ({ next }) => {
  try {
    return await next();
  } catch (err) {
    if (err instanceof TRPCError) throw err;
    if (err instanceof DomainNotFoundError) {
      throw new TRPCError({ code: "NOT_FOUND", message: err.message });
    }
    if (err instanceof DomainConflictError) {
      throw new TRPCError({ code: "CONFLICT", message: err.message });
    }
    throw new TRPCError({ code: "INTERNAL_SERVER_ERROR", message: "Unexpected server error" });
  }
});

const enforceAuth = t.middleware(({ ctx, next }) => {
  if (!ctx.user) {
    throw new TRPCError({ code: "UNAUTHORIZED", message: "Authentication required" });
  }
  return next({ ctx: { ...ctx, user: ctx.user } }); // Narrow `ctx.user` to non-null!
});

const hits = new Map<string, { count: number; resetAt: number }>();
const rateLimit = (maxRequests: number, windowMs: number) =>
  t.middleware(({ ctx, path, next }) => {
    const key = `${ctx.user?.tenantId ?? ctx.ip}:${path}`;
    const now = Date.now();
    const bucket = hits.get(key);
    if (!bucket || now >= bucket.resetAt) {
      hits.set(key, { count: 1, resetAt: now + windowMs });
    } else if (bucket.count >= maxRequests) {
      throw new TRPCError({ code: "TOO_MANY_REQUESTS", message: "Rate limit exceeded" });
    } else {
      bucket.count += 1;
    }
    return next();
  });

export const createTRPCRouter = t.router;
export const publicProcedure = t.procedure.use(mapDomainErrors);
export const protectedProcedure = publicProcedure.use(enforceAuth).use(rateLimit(60, 60_000));

export const appRouter = createTRPCRouter({
  document: createTRPCRouter({
    byId: protectedProcedure
      .input(z.object({ id: z.string().uuid() }))
      .query(async ({ ctx, input }) => {
        return { id: input.id, tenantId: ctx.user.tenantId, title: "Architecture RFC", updatedAt: new Date() };
      }),
  }),
});

export type AppRouter = typeof appRouter;
```

### 2. RSC Server Prefetching (`createTRPCOptionsProxy` + `HydrationBoundary`)
```tsx
import "server-only";
import { cache } from "react";
import { dehydrate, HydrationBoundary, QueryClient, defaultShouldDehydrateQuery } from "@tanstack/react-query";
import { createTRPCOptionsProxy } from "@trpc/tanstack-react-query";
import superjson from "superjson";
import { appRouter, type TRPCContext } from "./router";

export function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { staleTime: 30_000 },
      dehydrate: {
        serializeData: superjson.serialize,
        shouldDehydrateQuery: (q) => defaultShouldDehydrateQuery(q) || q.state.status === "pending",
      },
      hydrate: { deserializeData: superjson.deserialize },
    },
  });
}

export const getQueryClient = cache(makeQueryClient);

async function createRSCContext(): Promise<TRPCContext> {
  return { user: { id: "u_1", tenantId: "t_1", role: "admin" }, ip: "127.0.0.1", requestId: crypto.randomUUID() };
}

export const trpcServer = createTRPCOptionsProxy({
  ctx: createRSCContext,
  router: appRouter,
  queryClient: getQueryClient,
});

// Usage inside a Next.js App Router Server Component (`app/docs/[id]/page.tsx`):
export async function DocumentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const queryClient = getQueryClient();

  // Fire prefetch without blocking RSC streaming when paired with `pending` dehydration!
  void queryClient.prefetchQuery(trpcServer.document.byId.queryOptions({ id }));

  return (
    <HydrationBoundary state={dehydrate(queryClient)}>
      {/* Client child calls `useSuspenseQuery(trpc.document.byId.queryOptions({ id }))` */}
      <div data-doc-id={id} />
    </HydrationBoundary>
  );
}
```

## Anti-Patterns to Avoid
- **Module-level singleton `QueryClient` on the server**: Shares authenticated cached responses across different users' SSR requests (severe tenant data leak!). Always wrap `makeQueryClient` in React `cache()`.
- **Exporting runtime `appRouter` value into Client Components**: Pulls server-only DB drivers and secrets into the browser bundle. Import `import type { AppRouter }` only on the client and mark server helpers with `import "server-only"`.
- **Awaiting independent RSC prefetches serially when streaming**: Blocking `await queryClient.prefetchQuery(...)` delays TTFB; configure `shouldDehydrateQuery` to include `"pending"` queries so promises stream over `HydrationBoundary`.
- **Throwing raw `new Error("...")` for 404/403 states**: Defaults to HTTP 500 `INTERNAL_SERVER_ERROR` and triggers false client retries unless mapped to explicit `TRPCError` codes.

## Verification Commands
```bash
pnpm tsc --noEmit
pnpm vitest run
pnpm next build
```
