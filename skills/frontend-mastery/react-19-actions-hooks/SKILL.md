---
name: react-19-actions-hooks
description: "Use for React 19 Actions and concurrent forms with useActionState, useOptimistic and useFormStatus. Unwrap streamed promises with use(), handle native ref cleanup and preserve React Compiler purity."
---

# React 19 Actions, Concurrent Hooks & Compiler Purity

## Overview
Production reference for **React 19** concurrent primitives and **React Compiler** compatibility. Replaces manual `isLoading` / `error` `useState` boilerplate and legacy `forwardRef` wrappers with Action transitions (`useActionState`, `useFormStatus`, `useOptimistic`), render-time resource unwrapping (`use()`), native `ref` props with cleanup callbacks, and strict render idempotency.

## Architecture & Core Rules
- **Actions Over Manual Submit Handlers**: Pass async functions directly to `<form action={formAction}>` or run them inside `startTransition`. React automatically tracks pending transitions, sequences concurrent submissions, and resets uncontrolled forms on success.
- **Instant Optimistic Feedback**: Layer `useOptimistic` over canonical server props so mutations reflect in `<16ms` and automatically revert to canonical truth if the underlying Action throws or returns a failure state.
- **Streamed Promises via `use()`**: Create or initiate Promises on the server (or parent loader), pass the Promise prop across a `<Suspense>` boundary, and unwrap it with `use(promise)` inside the child component. Never instantiate a brand-new Promise inline inside the same component calling `use()`.
- **No `forwardRef` + Ref Cleanup Functions**: Accept `ref?: React.Ref<HTMLElement>` as a regular prop. When attaching imperative observers to callback refs, return a cleanup function directly from the ref callback instead of branching on `node === null`.
- **React Compiler Purity**: Keep render functions 100% pure and idempotent — never mutate props, context values, or external refs during render so automatic memoization remains sound.

## Production Implementation Blueprints

### 1. `useActionState` + `useOptimistic` + `useFormStatus` Mutation Flow
```tsx
// components/comments/comment-thread.tsx
'use client';

import * as React from 'react';
import { useActionState, useOptimistic } from 'react';
import { useFormStatus } from 'react-dom';

export interface CommentItem {
  id: string;
  body: string;
  pending?: boolean;
}

export interface PostCommentState {
  error: string | null;
}

function SubmitCommentButton() {
  // Must live inside a child component rendered within `<form>`
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
    >
      {pending ? 'Posting...' : 'Post Comment'}
    </button>
  );
}

export function CommentThread({
  comments,
  postCommentAction,
}: {
  comments: CommentItem[];
  postCommentAction: (prev: PostCommentState, formData: FormData) => Promise<PostCommentState>;
}) {
  const [optimisticComments, addOptimisticComment] = useOptimistic(
    comments,
    (current, draftBody: string) => [
      ...current,
      { id: `optimistic-${crypto.randomUUID()}`, body: draftBody, pending: true },
    ],
  );

  const [state, dispatchAction] = useActionState<PostCommentState, FormData>(
    async (prevState, formData) => {
      const body = String(formData.get('body') ?? '').trim();
      if (!body) return { error: 'Comment cannot be empty.' };
      addOptimisticComment(body);
      return postCommentAction(prevState, formData);
    },
    { error: null },
  );

  return (
    <section className="space-y-4">
      <ul className="space-y-2">
        {optimisticComments.map((item) => (
          <li
            key={item.id}
            className={`rounded-lg border border-border p-3 text-sm ${item.pending ? 'opacity-60' : ''}`}
          >
            {item.body}
          </li>
        ))}
      </ul>

      <form action={dispatchAction} className="space-y-2">
        <label htmlFor="comment-body" className="sr-only">Add a comment</label>
        <textarea
          id="comment-body"
          name="body"
          rows={3}
          aria-invalid={Boolean(state.error)}
          aria-describedby={state.error ? 'comment-error' : undefined}
          className="w-full rounded-md border border-input bg-background p-2.5 text-sm"
        />
        {state.error && <p id="comment-error" role="alert" className="text-xs text-destructive">{state.error}</p>}
        <SubmitCommentButton />
      </form>
    </section>
  );
}
```

### 2. Streamed Promise Unwrapping with `use()` + Native `ref` Cleanup
```tsx
// components/metrics/quota-panel.tsx
'use client';

import * as React from 'react';
import { use } from 'react';

export interface QuotaSnapshot {
  used: number;
  limit: number;
}

export function QuotaPanel({
  quotaPromise,
  onResizeWidth,
  ref,
}: {
  quotaPromise: Promise<QuotaSnapshot>;
  onResizeWidth?: (width: number) => void;
  ref?: React.Ref<HTMLDivElement>;
}) {
  // Suspends cleanly until parent/RSC-created promise resolves; supports conditional reads
  const quota = use(quotaPromise);

  const observerRef = React.useCallback(
    (node: HTMLDivElement | null) => {
      if (!node || !onResizeWidth) return;
      const ro = new ResizeObserver(([entry]) => {
        if (entry) onResizeWidth(Math.round(entry.contentRect.width));
      });
      ro.observe(node);
      // React 19 native ref cleanup callback: invoked automatically on unmount or ref swap
      return () => ro.disconnect();
    },
    [onResizeWidth],
  );

  return (
    <div
      ref={ref ?? observerRef}
      className="rounded-xl border border-border bg-card p-4 text-sm tabular-nums"
    >
      Quota Usage: {quota.used} / {quota.limit}
    </div>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Calling `useFormStatus()` in the same component that renders `<form>` | `pending` always stays `false` because `useFormStatus` only inspects an ancestor `<form>` context. | Extract a dedicated `<SubmitButton />` child component inside `<form>` (or read `isPending` 3rd tuple item from `useActionState`). |
| Calling `use(fetch('/api/data'))` directly inside component render | Creates a fresh Promise on every render tick, trapping React in an infinite Suspense re-render loop. | Instantiate the Promise in an RSC, route loader, or memoized cache outside the suspending leaf component. |
| Calling `addOptimistic(...)` outside a Form Action or `startTransition` | React logs an out-of-transition warning and immediately discards the optimistic state update. | Always invoke `useOptimistic` setters inside an Action or `React.startTransition(async () => { ... })`. |
| Mutating arrays/objects in render (`items.sort(...)`) under React Compiler | Corrupts props/memoized snapshots across renders, producing stale or out-of-order UI updates. | Clone before mutating (`items.toSorted(...)`) and keep render logic side-effect-free. |

## Verification Checklist
- [ ] Zero new components use `React.forwardRef`; `ref` is accepted directly via `React.ComponentProps<'element'>`.
- [ ] Failed Server Actions gracefully revert `useOptimistic` rows and surface accessible `role="alert"` feedback without losing user input when handled cleanly.
- [ ] Every component calling `use(promise)` is wrapped by an ancestor `<Suspense>` and `<ErrorBoundary>`.
- [ ] `eslint-plugin-react-hooks` (including React Compiler rules) passes with zero render-purity violations.
