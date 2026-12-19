---
name: zustand-state-management
description: "Use when managing client state with Zustand v5 in React and Next.js. Compose TypeScript slices, stabilize selectors with useShallow, isolate SSR stores per request with React Context and guard persist hydration."
---

# Zustand v5 State Management, Slices & SSR Safety

## Overview
Production client-state architecture for **Zustand v5** in React 19 and Next.js App Router applications. Enforces strict boundary separation (Zustand for client/UI domain state, TanStack Query/RSC for server cache), curried TypeScript `StateCreator` slices, reference-stable selectors via `useShallow`, per-request React Context store isolation for SSR/RSC, and mismatch-free `persist` hydration.

## Architecture & Core Rules
- **Strict State Ownership**: Store ephemeral UI state, multi-step wizard drafts, canvas/editor selection, and optimistic local preferences in Zustand. Never duplicate REST/GraphQL entity caches that belong in RSC props or TanStack Query.
- **SSR / Next.js Per-Request Store Isolation**: Module-global `create(...)` singletons are safe **only** in pure client-only SPAs. In Next.js App Router / SSR, instantiate stores via vanilla `createStore` inside a `'use client'` Context Provider (`useRef`) so server props initialize per-request instances without cross-request contamination.
- **Selector Reference Stability (`useShallow`)**: Zustand v5 uses `Object.is` equality via native `useSyncExternalStore`. Returning a new object literal (`(s) => ({ a: s.a, b: s.b })`) without `useShallow` triggers an infinite re-render loop (`Maximum update depth exceeded`).
- **Action Namespace Pattern**: Group store mutators under a stable `actions` sub-object (`useWorkspaceStore((s) => s.actions)`) so components dispatching events never subscribe to data changes.

## Production Implementation Blueprints

### 1. TypeScript Modular Slices + Vanilla `createStore` Factory
```ts
// stores/workspace-store.ts
import { createStore, type StateCreator } from 'zustand/vanilla';

export interface FilterSlice { density: 'compact' | 'comfortable'; selectedIds: string[]; }
export interface SidebarSlice { sidebarOpen: boolean; }

export interface WorkspaceActions {
  actions: {
    setDensity: (density: FilterSlice['density']) => void;
    toggleSelection: (id: string) => void;
    clearSelection: () => void;
    setSidebarOpen: (open: boolean) => void;
  };
}

export type WorkspaceState = FilterSlice & SidebarSlice & WorkspaceActions;

const createFilterSlice: StateCreator<WorkspaceState, [], [], FilterSlice> = () => ({
  density: 'comfortable', selectedIds: [],
});

const createSidebarSlice: StateCreator<WorkspaceState, [], [], SidebarSlice> = () => ({
  sidebarOpen: true,
});

export function createWorkspaceStore(initProps?: Partial<FilterSlice & SidebarSlice>) {
  return createStore<WorkspaceState>()((set, get, api) => ({
    ...createFilterSlice(set, get, api),
    ...createSidebarSlice(set, get, api),
    ...initProps,
    actions: {
      setDensity: (density) => set({ density }),
      toggleSelection: (id) =>
        set((s) => ({
          selectedIds: s.selectedIds.includes(id)
            ? s.selectedIds.filter((item) => item !== id)
            : [...s.selectedIds, id],
        })),
      clearSelection: () => set({ selectedIds: [] }),
      setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
    },
  }));
}

export type WorkspaceStoreApi = ReturnType<typeof createWorkspaceStore>;
```

### 2. Next.js RSC-Safe Store Provider & `useShallow` Consumption
```tsx
// stores/workspace-provider.tsx
'use client';

import * as React from 'react';
import { useStore } from 'zustand';
import { useShallow } from 'zustand/react/shallow';
import {
  createWorkspaceStore,
  type FilterSlice,
  type SidebarSlice,
  type WorkspaceState,
  type WorkspaceStoreApi,
} from './workspace-store';

const WorkspaceStoreContext = React.createContext<WorkspaceStoreApi | null>(null);

export function WorkspaceStoreProvider({
  children, initialState,
}: { children: React.ReactNode; initialState?: Partial<FilterSlice & SidebarSlice> }) {
  const storeRef = React.useRef<WorkspaceStoreApi | null>(null);
  if (!storeRef.current) storeRef.current = createWorkspaceStore(initialState);
  return <WorkspaceStoreContext value={storeRef.current}>{children}</WorkspaceStoreContext>;
}

export function useWorkspaceStore<T>(selector: (state: WorkspaceState) => T): T {
  const store = React.use(WorkspaceStoreContext);
  if (!store) throw new Error('useWorkspaceStore must be used within WorkspaceStoreProvider');
  return useStore(store, selector);
}

export function SelectionToolbar() {
  // useShallow prevents infinite render loops when selecting derived objects/tuples
  const { count, density } = useWorkspaceStore(
    useShallow((s) => ({ count: s.selectedIds.length, density: s.density })),
  );
  const { clearSelection, setDensity } = useWorkspaceStore((s) => s.actions);

  return (
    <div className="flex items-center gap-3 text-xs">
      <span className="tabular-nums">{count} selected</span>
      <button type="button" onClick={() => setDensity(density === 'compact' ? 'comfortable' : 'compact')}>
        Density: {density}
      </button>
      {count > 0 && (
        <button type="button" onClick={clearSelection}>
          Clear
        </button>
      )}
    </div>
  );
}
```

### 3. Hydration-Safe `persist` Middleware for Browser Preferences
```ts
// stores/preferences-store.ts
import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

interface LocalPrefsState {
  commandPalettePinned: boolean;
  togglePinned: () => void;
}

export const useLocalPrefsStore = create<LocalPrefsState>()(
  persist(
    (set) => ({
      commandPalettePinned: false,
      togglePinned: () => set((s) => ({ commandPalettePinned: !s.commandPalettePinned })),
    }),
    {
      name: 'ui-local-prefs-v1',
      storage: createJSONStorage(() => localStorage),
      // Prevents automatic synchronous read during SSR hydration pass;
      // trigger `void useLocalPrefsStore.persist.rehydrate()` inside a client mount `useEffect`.
      skipHydration: true,
    },
  ),
);
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Calling `useWorkspaceStore()` with no selector | Subscribes component to the *entire* store, re-rendering on every unrelated slice mutation. | Always pass an atomic primitive selector `(s) => s.sidebarOpen` or wrap multi-field picks in `useShallow`. |
| Returning `s.items.filter(...)` directly inside a Zustand v5 selector | `.filter()` allocates a new Array reference every check, causing `useSyncExternalStore` infinite render loops. | Select the raw `s.items` reference (or `useShallow` when element references are stable) and derive with `useMemo`. |
| Mutating module-global Zustand store from RSC props during render | Concurrent SSR requests overwrite each other's store state and trigger client hydration mismatches. | Scope SSR-seeded stores inside a React Context Provider via `createStore` + `useRef`. |
| Persisting entire store including functions or transient flags | `JSON.stringify` drops methods or restores stuck `isSubmitting: true` states from crashed tabs. | Use `partialize: (state) => ({ density: state.density })` and version keys with `version` + `migrate`. |

## Verification Checklist
- [ ] Every multi-field object or tuple selector in Zustand v5 wraps its picker in `useShallow` from `'zustand/react/shallow'`.
- [ ] Stores seeded with server/user data use `createStore` + Context Provider rather than module-level globals.
- [ ] Persisted stores specify explicit `name`, `version`, `partialize`, and `skipHydration: true` (with post-mount `rehydrate()`) in SSR apps.
- [ ] Store actions stay pure/immutable (`set((s) => ({ ... }))`) without in-place array `.push()` mutations unless `immer` middleware is enabled.
