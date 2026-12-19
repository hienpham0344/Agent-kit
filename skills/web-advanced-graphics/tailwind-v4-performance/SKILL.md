---
name: tailwind-v4-performance
description: "Use to optimize Tailwind CSS v4 Oxide compilation and browser rendering. Scope @source scanning, reduce @theme inline cascade costs, define @utility rules, animate typed @property values and contain paint in long feeds."
---

# Tailwind CSS v4 Oxide & Rendering Performance

## Overview
Build-time and browser-paint performance engineering guide for **Tailwind CSS v4** (Oxide Rust/Lightning CSS engine). Minimizes incremental compilation latency in monorepos, trims generated CSS payload size, eliminates runtime CSS-in-JS style injection overhead, and prevents main-thread layout/paint thrashing on complex interactive surfaces.

## Architecture & Core Rules
- **Explicit `@source` Boundaries in Monorepos**: Tailwind v4 auto-discovers source files via `.gitignore` heuristics, which can accidentally scan large Storybook builds, fixture JSONs, or sibling packages. Scope scanning explicitly with `@source` and `@source not` directives when monorepo rebuilds exceed `50ms`.
- **`@theme` vs. `@theme inline` Emission Discipline**:
  - `@theme` emits `:root` CSS custom properties for every declared token. Reserve it for tokens actually read at runtime via `var(--*)`.
  - `@theme inline` inlines values (or thin theme variable pointers) directly into generated utility rules without emitting redundant `:root` property tables.
- **Zero-Runtime `@utility` & `@custom-variant`**: Replace JavaScript Tailwind plugins (`plugin(({ addUtilities }) => ...)`) with native CSS `@utility` and `@custom-variant` blocks compiled directly by Lightning CSS.
- **Paint & Composite Budget**: Avoid large viewport `backdrop-filter: blur(24px+)` layers stacked over animated canvases or scrolling feeds. Isolate offscreen feed cards with `content-visibility: auto` and `contain-intrinsic-size`, and animate gradients via typed `@property` custom properties instead of background-position repaints.

## Production Implementation Blueprints

### 1. Scoped Monorepo `@source`, `@utility` & Typed `@property` CSS Entrypoint
```css
/* apps/web/app/globals.css */
@import "tailwindcss";

/* Scan app + shared UI package only; exclude generated fixtures and test snapshots */
@source "../components";
@source "../packages/ui/src";
@source not "../**/*.stories.tsx";
@source not "../__fixtures__";

@custom-variant dark (&:is(.dark *));
@custom-variant data-open (&[data-state="open"]);

/* Typed custom property enables smooth GPU angle interpolation without JS rAF */
@property --border-angle {
  syntax: "<angle>";
  inherits: false;
  initial-value: 0deg;
}

@theme inline {
  --color-surface: var(--surface);
  --color-surface-fg: var(--surface-fg);
  --animate-border-spin: border-spin 4s linear infinite;

  @keyframes border-spin {
    to {
      --border-angle: 360deg;
    }
  }
}

/* Native v4 custom utility supporting variants (`hover:content-auto-card`, `md:...`) */
@utility content-auto-card {
  content-visibility: auto;
  contain-intrinsic-size: auto 240px;
}

@utility conic-glow-border {
  background:
    linear-gradient(var(--surface), var(--surface)) padding-box,
    conic-gradient(from var(--border-angle), transparent 65%, var(--primary)) border-box;
  border: 1px solid transparent;
}
```

### 2. Static Token Extraction Safe Class Mapping (Zero Dynamic Concatenation)
```tsx
// components/metrics/status-pill.tsx
import * as React from 'react';

export type HealthTone = 'healthy' | 'degraded' | 'critical';

// Oxide static scanner extracts complete literal tokens at build time
const TONE_CLASSES: Record<HealthTone, string> = {
  healthy: 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 ring-emerald-500/25',
  degraded: 'bg-amber-500/12 text-amber-700 dark:text-amber-300 ring-amber-500/25',
  critical: 'bg-rose-500/12 text-rose-700 dark:text-rose-300 ring-rose-500/25',
};

export function StatusPill({ tone, label }: { tone: HealthTone; label: string }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${TONE_CLASSES[tone]}`}>
      {label}
    </span>
  );
}
```

### 3. Virtual-Lite Long Feed Containment with CSS Variables for Dynamic Coordinates
```tsx
// components/feed/contained-feed-card.tsx
import * as React from 'react';

export function ContainedFeedCard({
  title,
  accentHue,
  children,
}: {
  title: string;
  accentHue: number;
  children: React.ReactNode;
}) {
  // Pass dynamic runtime numbers via scoped CSS variables rather than generating arbitrary classes
  return (
    <article
      style={{ '--card-hue': accentHue } as React.CSSProperties}
      className="content-auto-card rounded-xl border border-border bg-[oklch(0.98_0.02_var(--card-hue))] p-4 dark:bg-[oklch(0.20_0.03_var(--card-hue))]"
    >
      <h3 className="text-sm font-semibold">{title}</h3>
      <div className="mt-2 text-sm text-muted-foreground">{children}</div>
    </article>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| String interpolation `` `bg-${color}-500` `` or `` `grid-cols-${n}` `` | Oxide never sees the complete utility token statically; styles vanish in production CSS builds. | Map variants through complete static string lookup objects (`TONE_CLASSES[tone]`) or CSS custom properties. |
| Importing `@import "tailwindcss"` inside 15 separate CSS modules | Compiles and duplicates theme/preflight layers across chunks, inflating CSS bundle size and HMR time. | Import `@import "tailwindcss"` once in the root stylesheet; use `@reference "../app/globals.css"` inside isolated CSS modules if `@apply` is required. |
| Stacking `backdrop-blur-xl` + `shadow-2xl` on 50 scrolling list rows | Forces per-frame GPU readback and offscreen texture blurring, dropping 120Hz scroll below 25fps. | Restrict `backdrop-blur` to 1–2 persistent chrome bars (header/dialog) and use opaque/alpha OKLCH fills on scrolling rows. |
| Animating `transition-all` on complex cards | Forces browser to interpolate layout/border/shadow properties unintentionally on hover or theme switch. | Scope transitions explicitly (`transition-colors`, `transition-transform`, `transition-opacity`). |

## Verification Checklist
- [ ] Production CSS bundle (`next build` / `vite build`) contains a single preflight/theme emission and compresses under `< 25 KB` gzipped for typical apps.
- [ ] Zero dynamic template-concatenated utility strings (`bg-${...}`, `text-[${...}]`) exist in source files.
- [ ] Long feed items (`> 50` cards) apply `content-visibility: auto` + `contain-intrinsic-size` or row virtualization.
- [ ] Chrome DevTools Rendering -> Paint Flashing shows zero full-page repaints during scroll and hover states.
