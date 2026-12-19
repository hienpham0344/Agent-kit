---
name: tanstack-query-v5-caching
description: "Use for TanStack Query v5 server state and caching. Build typed queryOptions factories, stream RSC data through HydrationBoundary, roll back optimistic mutations from snapshots and delegate errors with throwOnError."
---

# TanStack Query v5 Caching, SSR Hydration & Optimistic Mutations

## Overview
Production data-synchronization architecture for **TanStack Query v5** (`@tanstack/react-query`). Standardizes type-safe `queryOptions` factories, hierarchical cache invalidation, per-request Next.js RSC streaming hydration (`HydrationBoundary`), race-proof optimistic mutation rollbacks, and intentional `staleTime` / `gcTime` / `throwOnError` lifecycle control.

## Architecture & Core Rules
- **`queryOptions` as Single Source of Truth**: Never scatter raw string `queryKey` arrays across `useQuery`, `useSuspenseQuery`, `prefetchQuery`, and `getQueryData`. Co-locate `queryKey`, `queryFn`, and `staleTime` inside reusable `queryOptions(...)` factories so `queryClient.getQueryData(todoOptions(id).queryKey)` inherits exact TypeScript inference.
- **Per-Request SSR `QueryClient`**: Never instantiate a module-global `new QueryClient()` on the server (which leaks authenticated cache entries across users). Create a request-scoped `QueryClient` on the server (via `React.cache`) and a stable browser singleton on the client.
- **v5 Naming & Lifecycle Discipline**:
  - `isPending` means *no cached data yet*; `isFetching` means *network request in flight*; `isLoading` equals `isPending && isFetching`.
  - `gcTime` (formerly `cacheTime`, default `5m`) controls inactive memory eviction; `staleTime` controls background refetch freshness (`>= 30_000ms` recommended after SSR hydration to prevent immediate duplicate client refetches).
- **Four-Step Optimistic Mutation Protocol**: Always `cancelQueries` -> snapshot previous data -> apply `setQueryData` -> rollback in `onError` and `invalidateQueries` in `onSettled`.

## Production Implementation Blueprints

### 1. Hierarchical `queryOptions` Factory
```ts
// queries/tasks.ts
import { queryOptions } from '@tanstack/react-query';

export interface Task {
  id: string;
  title: string;
  completed: boolean;
}

export const taskKeys = {
  all: ['tasks'] as const,
  lists: () => [...taskKeys.all, 'list'] as const,
  list: (projectId: string) => [...taskKeys.lists(), { projectId }] as const,
  detail: (taskId: string) => [...taskKeys.all, 'detail', taskId] as const,
};

export const projectTasksOptions = (projectId: string) =>
  queryOptions({
    queryKey: taskKeys.list(projectId),
    queryFn: async ({ signal }): Promise<Task[]> => {
      const res = await fetch(`/api/projects/${projectId}/tasks`, { signal });
      if (!res.ok) throw new Error(`Failed loading tasks (${res.status})`);
      return res.json() as Promise<Task[]>;
    },
    staleTime: 60_000,
    gcTime: 5 * 60_000,
  });
```

### 2. SSR / RSC Safe `QueryClient` & `HydrationBoundary`
```tsx
// lib/get-query-client.ts
import { defaultShouldDehydrateQuery, isServer, QueryClient } from '@tanstack/react-query';

function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { staleTime: 60_000, retry: 1 },
      dehydrate: {
        // Include pending queries so RSC can stream promises into client Suspense!
        shouldDehydrateQuery: (query) =>
          defaultShouldDehydrateQuery(query) || query.state.status === 'pending',
      },
    },
  });
}

let browserQueryClient: QueryClient | undefined;

export function getQueryClient() {
  if (isServer) return makeQueryClient();
  browserQueryClient ??= makeQueryClient();
  return browserQueryClient;
}
```

```tsx
// app/projects/[projectId]/page.tsx
import { dehydrate, HydrationBoundary } from '@tanstack/react-query';
import { getQueryClient } from '@/lib/get-query-client';
import { projectTasksOptions } from '@/queries/tasks';
import { ProjectTaskBoard } from './project-task-board';

export default async function ProjectTasksPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  const queryClient = getQueryClient();
  // Non-awaited prefetch streams directly when paired with `useSuspenseQuery` on client
  void queryClient.prefetchQuery(projectTasksOptions(projectId));

  return (
    <HydrationBoundary state={dehydrate(queryClient)}>
      <ProjectTaskBoard projectId={projectId} />
    </HydrationBoundary>
  );
}
```

### 3. Race-Proof Optimistic Mutation with Snapshot Rollback
```tsx
// hooks/use-toggle-task.ts
'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { projectTasksOptions, type Task } from '@/queries/tasks';

export function useToggleTask(projectId: string) {
  const queryClient = useQueryClient();
  const listOpts = projectTasksOptions(projectId);

  return useMutation({
    mutationFn: async ({ taskId, completed }: { taskId: string; completed: boolean }) => {
      const res = await fetch(`/api/tasks/${taskId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ completed }),
      });
      if (!res.ok) throw new Error('Unable to update task');
      return res.json() as Promise<Task>;
    },
    onMutate: async ({ taskId, completed }) => {
      await queryClient.cancelQueries({ queryKey: listOpts.queryKey });
      const previousTasks = queryClient.getQueryData(listOpts.queryKey);

      queryClient.setQueryData(listOpts.queryKey, (old) =>
        old?.map((task) => (task.id === taskId ? { ...task, completed } : task)),
      );

      return { previousTasks };
    },
    onError: (_err, _vars, context) => {
      if (context?.previousTasks) {
        queryClient.setQueryData(listOpts.queryKey, context.previousTasks);
      }
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: listOpts.queryKey });
    },
  });
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Module-scope `const queryClient = new QueryClient()` in Next.js SSR | Cross-tenant data leak: User B hydrates cached private queries fetched during User A's SSR request. | Always allocate a fresh `QueryClient` per server request (`isServer ? makeQueryClient() : browserSingleton`). |
| Leaving `staleTime: 0` on SSR-prefetched queries | Client immediately fires a redundant network refetch on hydration mount, doubling API traffic. | Set default `staleTime` to `30_000–60_000ms` so hydrated data stays fresh across mount. |
| Optimistic `setQueryData` without awaiting `cancelQueries` first | An in-flight background GET resolves *after* the optimistic write and overwrites the UI back to stale state. | Always `await queryClient.cancelQueries({ queryKey })` as line 1 of `onMutate`. |
| Using `throwOnError: true` on non-critical widget queries without a local `<ErrorBoundary>` | A secondary sidebar badge `500` crashes the entire application shell. | Reserve `throwOnError` / `useSuspenseQuery` for locally bounded panels, or render inline `isError` fallbacks for non-critical widgets. |

## Verification Checklist
- [ ] All query keys and fetchers are exported via `queryOptions` / `infiniteQueryOptions` factories with `AbortSignal` forwarded to `fetch`.
- [ ] Server-side rendering never shares a `QueryClient` instance across concurrent requests.
- [ ] Simulated `500` errors on optimistic mutations cleanly restore the exact pre-mutation cache snapshot.
- [ ] `onSuccess` / `onError` callbacks live on `useMutation` (never removed v4 `useQuery` callbacks).
