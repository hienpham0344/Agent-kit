---
name: motion-choreography-microinteractions
description: "Use to choreograph 60fps UI microinteractions with Motion v12 layoutId and AnimatePresence. Combine shared elements, CSS scroll-driven animations and the View Transitions API with reduced-motion fallbacks."
---

# Motion Choreography & 60fps Microinteractions

## Overview
Production animation architecture combining **Motion v12 (`motion/react`)**, native **CSS Scroll-Driven Animations**, and the **View Transitions API**. Delivers responsive spatial continuity while protecting Core Web Vitals (**INP < 200ms**, **CLS = 0**) and honoring OS-level `prefers-reduced-motion` preferences.

## Architecture & Core Rules
- **Compositor-Only Property Discipline**: Animate exclusively GPU-composited properties (`transform`, `opacity`, `clip-path`, `filter`). Never animate layout geometry (`width`, `height`, `top`, `left`, `margin`, `padding`) directly; use Motion's FLIP `layout` / `layoutId` engine when bounds change.
- **Tiered Engine Selection**:
  1. **CSS Transitions & Keyframes**: Hover, focus, press states (`120–180ms`).
  2. **CSS Scroll-Driven (`scroll()` / `view()`)**: Reading progress bars and viewport-linked reveals running off the main thread.
  3. **View Transitions API**: Cross-state or route DOM morphs where old and new trees don't coexist simultaneously.
  4. **Motion v12 (`motion/react`)**: Interruptible spring physics, shared-element `layoutId` indicators, exit choreography (`AnimatePresence`), and gesture velocity.
- **Mandatory Reduced-Motion Compliance**: Wrap application shells in `<MotionConfig reducedMotion="user">` so spatial translations collapse automatically into accessible opacity crossfades when users request reduced motion, and guard CSS scroll/view animations with `@media (prefers-reduced-motion: no-preference)`.
- **Microinteraction Timing Budget**: Keep routine UI feedback fast (`140–220ms` or snappy springs `stiffness: 420, damping: 32`) and never block pointer/click handlers on exit animations (`pointer-events: none` on exiting nodes).

## Production Implementation Blueprints

### 1. Motion v12 Shared-Element `layoutId` & Exit Choreography
```tsx
// components/ui/animated-segmented-tabs.tsx
'use client';

import * as React from 'react';
import { AnimatePresence, MotionConfig, motion } from 'motion/react';

export interface TabItem {
  id: string;
  label: string;
  panel: React.ReactNode;
}

export function AnimatedSegmentedTabs({ items }: { items: TabItem[] }) {
  const [activeId, setActiveId] = React.useState(items[0]?.id ?? '');
  const groupId = React.useId();
  const activeTab = items.find((item) => item.id === activeId) ?? items[0];

  return (
    <MotionConfig reducedMotion="user">
      <div className="space-y-3">
        <div role="tablist" className="inline-flex rounded-lg border border-border bg-muted p-1">
          {items.map((item) => {
            const selected = item.id === activeTab.id;
            return (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => setActiveId(item.id)}
                className="relative rounded-md px-3.5 py-1.5 text-sm font-medium text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                {selected && (
                  <motion.span
                    layoutId={`pill-${groupId}`}
                    transition={{ type: 'spring', stiffness: 460, damping: 34 }}
                    className="absolute inset-0 rounded-md bg-background shadow-xs"
                  />
                )}
                <span className="relative z-10">{item.label}</span>
              </button>
            );
          })}
        </div>

        <div className="relative overflow-hidden rounded-xl border border-border bg-card p-4">
          <AnimatePresence mode="popLayout" initial={false}>
            <motion.div
              key={activeTab.id}
              role="tabpanel"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6, pointerEvents: 'none' }}
              transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            >
              {activeTab.panel}
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </MotionConfig>
  );
}
```

### 2. Main-Thread-Free CSS Scroll-Driven Animations
```css
/* styles/scroll-choreography.css */
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: scroll()) {
    .reading-progress-bar {
      transform-origin: 0% 50%;
      animation: scale-progress linear both;
      animation-timeline: scroll(root block);
    }

    @keyframes scale-progress {
      from { transform: scaleX(0); }
      to { transform: scaleX(1); }
    }
  }

  @supports (animation-timeline: view()) {
    .reveal-on-view {
      animation: card-enter linear both;
      animation-timeline: view(block);
      animation-range: entry 10% cover 28%;
    }

    @keyframes card-enter {
      from {
        opacity: 0;
        transform: translateY(16px) scale(0.98);
      }
      to {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }
  }
}
```

### 3. Progressive View Transitions API Helper
```tsx
// lib/view-transition.ts
import * as React from 'react';
import { flushSync } from 'react-dom';

export function transitionWithViewApi(update: () => void) {
  const prefersReduced =
    typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (
    prefersReduced ||
    typeof document === 'undefined' ||
    !('startViewTransition' in document)
  ) {
    React.startTransition(update);
    return;
  }

  (document as Document & { startViewTransition: (cb: () => void) => unknown }).startViewTransition(() => {
    flushSync(update);
  });
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Importing from legacy `'framer-motion'` in React 19 / RSC files without `'use client'` | Build errors or bloated legacy bundle entrypoints across Server Components. | Declare `'use client'` on interactive leaves and import from `'motion/react'`. |
| Hardcoding static `layoutId="active-pill"` on reusable components | Multiple instances on the same page hijack each other's pill across the screen. | Namespace `layoutId` with `React.useId()` (e.g., ``layoutId={`pill-${id}`}``) or `<LayoutGroup id={id}>`. |
| Missing stable unique `key` on direct children of `<AnimatePresence>` | Exit animations never fire or duplicate ghost nodes linger in the DOM. | Put `<AnimatePresence>` outside conditionals and assign stable `key`s to immediate `motion.*` children. |
| Using `AnimatePresence mode="wait"` on rapid tab/filter switches | Blocks incoming UI until exit finishes, adding `200ms+` perceived latency and hurting INP. | Prefer `mode="popLayout"` with `pointerEvents: 'none'` on exiting layers so incoming content responds immediately. |

## Verification Checklist
- [ ] Enabling `prefers-reduced-motion: reduce` in DevTools disables spatial slide/zoom motion while preserving clear focus/active state feedback.
- [ ] Performance trace under 4x CPU throttling shows zero layout-thrashing purple bars during animation frames (`transform`/`opacity` only).
- [ ] Rapidly clicking across 5 tabs or deleting list items mid-animation interrupts smoothly without stuck ghost elements.
- [ ] Unsupported browsers degrade gracefully when `document.startViewTransition` or `animation-timeline` is absent.
