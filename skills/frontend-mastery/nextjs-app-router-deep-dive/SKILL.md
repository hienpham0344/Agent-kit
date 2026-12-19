---
name: nextjs-app-router-deep-dive
description: "Use when designing Next.js 15/16 App Router pages with async request APIs, RSC streaming and client boundaries. Apply 'use cache' and tag revalidation, secure Server Actions, and build modals with parallel and intercepting routes."
---

# Next.js 15/16 App Router Deep Dive

## Overview
Production architecture guide for **Next.js 15 and 16 App Router** applications. Enforces asynchronous request APIs (`await params`, `await searchParams`, `await cookies()`, `await headers()`), explicit Cache Components (`'use cache'`, `cacheLife`, `cacheTag`, `revalidateTag`), tight React Server Component (RSC) to `'use client'` leaf boundaries, parallel/intercepting modal routes, and zero-trust Server Action validation.

## Architecture & Core Rules
- **Strictly Async Dynamic APIs**: In Next.js 15/16, `params`, `searchParams`, `cookies()`, `headers()`, and `draftMode()` return Promises. Always `await` them before property access.
- **Explicit Caching (`'use cache'`)**: Dynamic `fetch` calls are uncached by default. Isolate cacheable DB/API reads into pure async functions annotated with `'use cache'`, `cacheLife('<profile>')`, and `cacheTag('<tag>')` — never read raw `cookies()` or `headers()` inside a `'use cache'` scope.
- **RSC-First Leaf Composition**: Keep pages and layouts as Server Components. Push `'use client'` down to interactive leaf controls, passing Server Components *through* Client wrappers via `children` slots so server subtrees never enter the client bundle.
- **Eliminate Sequential Waterfalls**: Kick off independent promises concurrently (`Promise.all`) or wrap slow secondary panels in granular `<Suspense fallback={...}>` streaming boundaries.
- **Public-Endpoint Server Actions**: Every `'use server'` exported function is an externally reachable HTTP `POST` endpoint. Authenticate the session, authorize resource ownership, and validate payloads with Zod inside *every* action.

## Production Implementation Blueprints

### 1. Async `params` + Next.js 16 `'use cache'` + Concurrent Streaming Page
```tsx
// lib/projects-cache.ts
import { cacheLife, cacheTag } from 'next/cache';
import { db } from '@/lib/db';

export async function getCachedProject(orgSlug: string, projectId: string) {
  'use cache';
  cacheLife('minutes');
  cacheTag(`project:${projectId}`, `org-projects:${orgSlug}`);

  return db.project.findFirst({
    where: { id: projectId, organization: { slug: orgSlug } },
    select: { id: true, name: true, status: true, updatedAt: true },
  });
}
```

```tsx
// app/[orgSlug]/projects/[projectId]/page.tsx
import { Suspense } from 'react';
import { notFound } from 'next/navigation';
import { getCachedProject } from '@/lib/projects-cache';
import { ActivityFeedServer, ActivityFeedSkeleton } from './activity-feed';
import { ProjectRenameClientForm } from './project-rename-form';

interface ProjectPageProps {
  params: Promise<{ orgSlug: string; projectId: string }>;
  searchParams: Promise<{ tab?: string }>;
}

export default async function ProjectPage({ params, searchParams }: ProjectPageProps) {
  const [{ orgSlug, projectId }, { tab = 'overview' }] = await Promise.all([params, searchParams]);
  const project = await getCachedProject(orgSlug, projectId);
  if (!project) notFound();

  return (
    <main className="mx-auto max-w-5xl space-y-6 p-6">
      <header className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">{project.name}</h1>
        <ProjectRenameClientForm projectId={project.id} initialName={project.name} />
      </header>
      {tab === 'overview' && (
        <Suspense fallback={<ActivityFeedSkeleton />}>
          <ActivityFeedServer projectId={project.id} />
        </Suspense>
      )}
    </main>
  );
}
```

### 2. Zero-Trust Server Action with Auth, Zod & Tag Revalidation
```ts
// app/[orgSlug]/projects/[projectId]/actions.ts
'use server';

import { revalidateTag } from 'next/cache';
import { z } from 'zod';
import { requireSession } from '@/lib/auth';
import { db } from '@/lib/db';

const renameProjectSchema = z.object({
  projectId: z.string().uuid(),
  name: z.string().trim().min(3, 'Name must be at least 3 characters').max(80),
});

export type RenameActionState = {
  ok: boolean;
  error?: string;
  fieldErrors?: Partial<Record<'name', string[]>>;
};

export async function renameProjectAction(
  _prev: RenameActionState,
  formData: FormData,
): Promise<RenameActionState> {
  const session = await requireSession();
  const parsed = renameProjectSchema.safeParse({
    projectId: formData.get('projectId'),
    name: formData.get('name'),
  });

  if (!parsed.success) {
    return {
      ok: false,
      fieldErrors: parsed.error.flatten().fieldErrors,
    };
  }

  const membership = await db.projectMember.findFirst({
    where: {
      projectId: parsed.data.projectId,
      userId: session.user.id,
      role: { in: ['OWNER', 'ADMIN'] },
    },
    select: { project: { select: { organization: { select: { slug: true } } } } },
  });

  if (!membership) {
    return { ok: false, error: 'Insufficient permissions to rename this project.' };
  }

  await db.project.update({
    where: { id: parsed.data.projectId },
    data: { name: parsed.data.name },
  });

  revalidateTag(`project:${parsed.data.projectId}`);
  revalidateTag(`org-projects:${membership.project.organization.slug}`);
  return { ok: true };
}
```

### 3. Parallel & Intercepting Modal Route Layout
```tsx
// app/[orgSlug]/layout.tsx
// Pair `app/[orgSlug]/@modal/default.tsx` (`export default () => null`)
// with `app/[orgSlug]/@modal/(.)projects/[projectId]/preview/page.tsx`
// so soft `<Link>` clicks open an accessible modal while hard refreshes render the full page.
export default function OrgLayout({
  children,
  modal,
}: {
  children: React.ReactNode;
  modal: React.ReactNode;
}) {
  return (
    <>
      {children}
      {modal}
    </>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Synchronous `params.id` or `cookies().get(...)` access | Throws runtime errors in Next.js 15/16 where dynamic request APIs are asynchronous Promises. | Always `const { id } = await params` and `const jar = await cookies()`. |
| Marking top-level `page.tsx` or `layout.tsx` with `'use client'` | Pulls entire route dependency graph into client bundle and disables direct server data access. | Keep route entrypoints as RSCs; isolate interactive widgets into small `'use client'` components. |
| Calling `redirect()` inside a `try { ... } catch` block | Next.js implements `redirect()` and `notFound()` by throwing internal control-flow exceptions that `catch` swallows. | Invoke `redirect()` outside `try/catch` or rethrow via `unstable_rethrow(err)`. |
| Missing `default.tsx` inside `@modal` parallel route slots | Hard browser reloads on unmatched child routes fail with a `404` because the parallel slot has no fallback state. | Always provide `default.tsx` returning `null` for every optional `@slot`. |

## Verification Checklist
- [ ] All dynamic route `params`, `searchParams`, `cookies()`, and `headers()` calls are properly typed as `Promise<...>` and awaited.
- [ ] Every `'use server'` action enforces authentication, resource authorization, and Zod input parsing before mutating state.
- [ ] Every `@slot` parallel route directory contains a `default.tsx` fallback so hard refreshes never 404.
- [ ] No database ORM instances, secret env vars, or non-serializable classes cross from RSC props into `'use client'` modules.
