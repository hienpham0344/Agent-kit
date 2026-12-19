---
name: tanstack-router-url-state
description: "Use when managing type-safe URL state with TanStack Router. Validate search parameters with Zod, prefetch TanStack Query data in route loaders, isolate errors with route boundaries and adapt shared filters to Next.js with nuqs."
---

# TanStack Router & Type-Safe URL State Architecture

## Overview
End-to-end blueprint for treating the browser URL as a validated, type-safe state machine using **TanStack Router** (`@tanstack/react-router`), **Zod** search parameter schemas (`@tanstack/zod-adapter`), **TanStack Query** route loader prefetching, and **`nuqs`** when sharing URL state semantics in Next.js App Router applications. Eliminates untyped `URLSearchParams` string parsing, `useEffect` fetch waterfalls, and full-tree re-renders on query-string changes.

## Architecture & Core Rules
- **Schema-Validated URL Boundary**: Every route that reads query parameters must declare `validateSearch` backed by a Zod schema with explicit `.default()` / `fallback(...)` values so malformed URLs degrade safely instead of crashing route rendering.
- **Loader + TanStack Query Integration**: Extract search dependencies via `loaderDeps`, then prefetch in `loader` using `context.queryClient.ensureQueryData(queryOptions(...))`. Components read via `useSuspenseQuery` with zero loading waterfalls.
- **Fine-Grained Search Selectors**: Subscribe only to the slice of URL state a component consumes (`Route.useSearch({ select: (s) => s.tab })`) so typing in a filter input or changing pagination never re-renders sibling panels.
- **Route-Scoped Resilience**: Attach `pendingComponent`, `pendingMs`, and `errorComponent` at the route segment level so slow transitions keep parent navigation interactive and failures offer localized retry recovery.

## Production Implementation Blueprints

### 1. Zod Search Validation + `loaderDeps` + TanStack Query Prefetching
```tsx
// routes/invoices.tsx
import { createFileRoute, ErrorComponentProps } from '@tanstack/react-router';
import { fallback, zodValidator } from '@tanstack/zod-adapter';
import { queryOptions, useSuspenseQuery, type QueryClient } from '@tanstack/react-query';
import { z } from 'zod';

export const invoiceSearchSchema = z.object({
  page: fallback(z.coerce.number().int().positive(), 1).default(1),
  status: fallback(z.enum(['all', 'open', 'paid', 'overdue']), 'all').default('all'),
  q: fallback(z.string(), '').default(''),
  sort: fallback(z.enum(['issuedAt.desc', 'amount.desc']), 'issuedAt.desc').default('issuedAt.desc'),
});

export type InvoiceSearch = z.infer<typeof invoiceSearchSchema>;

export const invoicesQueryOptions = (deps: InvoiceSearch) =>
  queryOptions({
    queryKey: ['invoices', deps] as const,
    queryFn: async ({ signal }) => {
      const params = new URLSearchParams({
        page: String(deps.page),
        status: deps.status,
        q: deps.q,
        sort: deps.sort,
      });
      const res = await fetch(`/api/invoices?${params.toString()}`, { signal });
      if (!res.ok) throw new Error(`Invoice fetch failed (${res.status})`);
      return res.json() as Promise<{ items: { id: string; customer: string; total: number }[]; totalPages: number }>;
    },
    staleTime: 30_000,
  });

export interface RouterAppContext {
  queryClient: QueryClient;
}

export const Route = createFileRoute('/invoices')({
  validateSearch: zodValidator(invoiceSearchSchema),
  loaderDeps: ({ search }) => ({
    page: search.page,
    status: search.status,
    q: search.q,
    sort: search.sort,
  }),
  loader: ({ context, deps }) => context.queryClient.ensureQueryData(invoicesQueryOptions(deps)),
  pendingMs: 180,
  pendingComponent: () => <div className="h-64 animate-pulse rounded-lg bg-muted" aria-busy="true" />,
  errorComponent: ({ error, reset }: ErrorComponentProps) => (
    <div role="alert" className="rounded-lg border border-destructive/40 bg-destructive/10 p-4">
      <p className="text-sm font-medium text-destructive">{error.message}</p>
      <button
        type="button"
        onClick={reset}
        className="mt-3 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground"
      >
        Retry Route Load
      </button>
    </div>
  ),
  component: InvoicesRouteComponent,
});

function InvoicesRouteComponent() {
  const deps = Route.useLoaderDeps();
  const { data } = useSuspenseQuery(invoicesQueryOptions(deps));
  return (
    <div className="space-y-4">
      <InvoiceStatusTabs />
      <ul className="divide-y divide-border rounded-lg border border-border">
        {data.items.map((inv) => (
          <li key={inv.id} className="flex justify-between px-4 py-3 text-sm tabular-nums">
            <span>{inv.customer}</span>
            <span>${(inv.total / 100).toFixed(2)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
```

### 2. Selective Search Subscription & Atomic Reducer Navigation
```tsx
// components/invoices/invoice-status-tabs.tsx
import { useNavigate } from '@tanstack/react-router';
import { Route, type InvoiceSearch } from '@/routes/invoices';

const STATUSES: InvoiceSearch['status'][] = ['all', 'open', 'paid', 'overdue'];

export function InvoiceStatusTabs() {
  // Structural selection: re-renders ONLY when `status` changes, ignoring `page` or `q`
  const activeStatus = Route.useSearch({ select: (s) => s.status });
  const navigate = useNavigate({ from: Route.fullPath });

  return (
    <div role="tablist" aria-label="Filter invoices by status" className="flex gap-1 rounded-lg bg-muted p-1">
      {STATUSES.map((status) => (
        <button
          key={status}
          type="button"
          role="tab"
          aria-selected={activeStatus === status}
          onClick={() =>
            navigate({
              search: (prev) => ({ ...prev, status, page: 1 }),
              replace: false,
            })
          }
          className="rounded-md px-3 py-1.5 text-xs font-medium capitalize aria-selected:bg-background aria-selected:shadow-xs"
        >
          {status}
        </button>
      ))}
    </div>
  );
}
```

### 3. Shared URL State Adapter in Next.js App Router via `nuqs`
```tsx
// lib/invoice-search-params.ts
import { createSearchParamsCache, parseAsInteger, parseAsString, parseAsStringLiteral } from 'nuqs/server';

export const invoiceParsers = {
  page: parseAsInteger.withDefault(1),
  status: parseAsStringLiteral(['all', 'open', 'paid', 'overdue'] as const).withDefault('all'),
  q: parseAsString.withDefault(''),
};

export const invoiceSearchCache = createSearchParamsCache(invoiceParsers);
// Client components consume `useQueryStates(invoiceParsers, { shallow: false })`
// Server Components parse `await invoiceSearchCache.parse(searchParams)`
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Mirroring URL search params into `useState` via `useEffect` | Double renders, stale browser Back/Forward history, and race conditions between local input state and URL commits. | Read directly from `Route.useSearch` (or `useQueryStates`) and debounce only text inputs at the event edge. |
| Reading `search` inside `loader` without declaring `loaderDeps` | TanStack Router prohibits undeclared search reads in loaders so cache keys stay deterministic; omitting `loaderDeps` skips reloads. | Map required search fields explicitly in `loaderDeps` and read `deps` inside `loader`. |
| Throwing uncaught Zod errors on user-edited query strings | Hand-edited `?page=abc` crashes the entire page instead of falling back to page `1`. | Wrap each field in `@tanstack/zod-adapter` `fallback(schema, defaultVal)`. |
| Replacing search object (`search: { status: 'paid' }`) instead of functional updater | Wipes sibling query params (`sort`, `q`, `view`) owned by other components on the page. | Always pass a functional reducer: `search: (prev) => ({ ...prev, status: 'paid', page: 1 })`. |

## Verification Checklist
- [ ] `router` registers global `Register { router: typeof router }` module augmentation so `<Link to="..." search={...}>` fails `tsc` on invalid paths or search types.
- [ ] Corrupting URL query values manually (`?page=-9&status=invalid`) falls back cleanly to schema defaults without throwing.
- [ ] Browser Back/Forward buttons step cleanly through discrete filter changes while debounced text typing uses `replace: true`.
- [ ] Changing pagination (`page`) does not re-render unrelated filter components subscribed via `useSearch({ select })`.
