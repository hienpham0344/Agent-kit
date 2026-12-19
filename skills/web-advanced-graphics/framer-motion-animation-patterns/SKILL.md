---
name: framer-motion-animation-patterns
description: "Use when building high-FPS Framer Motion graphics with Motion v12. Trim bundles with LazyMotion, drive pointer effects with MotionValue and springs without React re-renders, and animate FLIP layouts and SVG path drawing."
---

# Motion v12 Advanced Graphics & Zero-Rerender Pipelines

## Overview
Advanced interactive graphics and physics choreography guide for **Motion v12 (`motion/react`)** (formerly Framer Motion). Focuses on strict bundle slimming (`LazyMotion` + `m`), zero-React-rerender `MotionValue` pointer/scroll pipelines, spring differential equation tuning, distortion-free FLIP `layout` projection, and hardware-accelerated SVG path drawing.

## Architecture & Core Rules
- **Bundle Discipline (`LazyMotion` + `m`)**: Full `<motion.div>` bundles layout projection, drag gestures, and animation drivers (~34 KB+ minified). Wrap feature trees in `<LazyMotion features={domAnimation} strict>` and render `<m.div>` (~4.6 KB initial footprint), upgrading to `domMax` asynchronously only on routes needing `layout` or `drag`.
- **Zero-Rerender `MotionValue` Pipelines**: Never track `mousemove`, `pointermove`, `wheel`, or `scroll` coordinates in React `useState`. Bind pointer coordinates into `useMotionValue`, smooth with `useSpring`, and derive transforms/gradients with `useTransform` / `useMotionTemplate` so 120Hz updates mutate the DOM directly with **zero React component re-renders**.
- **Spring Physics Calibration**:
  - **Snappy Control (`stiffness: 500, damping: 35, mass: 0.8`)**: Switches, magnetic buttons, command palettes.
  - **Spatial Panel (`stiffness: 320, damping: 30, mass: 1`)**: Drawers, shared-element cards, accordions.
  - ** Critically Damped Rule**: Keep damping ratio $\zeta = \frac{c}{2\sqrt{km}} \approx 0.85 - 1.0$ on enterprise UIs so panels settle briskly without rubbery oscillation.
- **FLIP Projection Hygiene**: When using `layout` on containers whose aspect ratio morphs, apply inline `style={{ borderRadius: 16 }}` on the `motion` element (not just CSS classes) and set `layout="position"` on text children so Motion counter-scales border radii and prevents stretched typography.

## Production Implementation Blueprints

### 1. Tree-Shaken `LazyMotion` Shell (`domAnimation` Strict Mode)
```tsx
// components/motion/lazy-motion-provider.tsx
'use client';

import * as React from 'react';
import { domAnimation, LazyMotion, MotionConfig, m } from 'motion/react';

export function LazyMotionProvider({ children }: { children: React.ReactNode }) {
  return (
    <LazyMotion features={domAnimation} strict>
      <MotionConfig reducedMotion="user">{children}</MotionConfig>
    </LazyMotion>
  );
}

export function FadeScaleCard({ children }: { children: React.ReactNode }) {
  return (
    <m.div
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ type: 'spring', stiffness: 420, damping: 32 }}
      className="rounded-xl border border-border bg-card p-5"
    >
      {children}
    </m.div>
  );
}
```

### 2. Zero-Rerender 3D Tilt & Spotlight Card via `MotionValue`
```tsx
// components/motion/spotlight-tilt-card.tsx
'use client';

import * as React from 'react';
import { motion, useMotionTemplate, useMotionValue, useSpring, useTransform } from 'motion/react';

export function SpotlightTiltCard({ children }: { children: React.ReactNode }) {
  const pointerX = useMotionValue(0.5);
  const pointerY = useMotionValue(0.5);
  const pixelX = useMotionValue(0);
  const pixelY = useMotionValue(0);

  const smoothX = useSpring(pointerX, { stiffness: 300, damping: 28 });
  const smoothY = useSpring(pointerY, { stiffness: 300, damping: 28 });

  const rotateX = useTransform(smoothY, [0, 1], [7, -7]);
  const rotateY = useTransform(smoothX, [0, 1], [-7, 7]);
  const spotlightBg = useMotionTemplate`radial-gradient(320px circle at ${pixelX}px ${pixelY}px, oklch(0.66 0.18 264 / 0.16), transparent 80%)`;

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    pixelX.set(x);
    pixelY.set(y);
    pointerX.set(x / rect.width);
    pointerY.set(y / rect.height);
  };

  const handlePointerLeave = () => {
    pointerX.set(0.5);
    pointerY.set(0.5);
  };

  return (
    <div style={{ perspective: 900 }}>
      <motion.div
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        style={{ rotateX, rotateY, transformStyle: 'preserve-3d' }}
        className="group relative overflow-hidden rounded-2xl border border-border bg-card p-6"
      >
        <motion.div
          aria-hidden="true"
          style={{ background: spotlightBg }}
          className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-200 group-hover:opacity-100"
        />
        <div className="relative z-10">{children}</div>
      </motion.div>
    </div>
  );
}
```

### 3. Hardware-Accelerated SVG Vector Stroke Choreography
```tsx
// components/motion/animated-check-glyph.tsx
'use client';

import { motion } from 'motion/react';

export function AnimatedCheckGlyph({ active }: { active: boolean }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="size-6 stroke-primary" strokeWidth={2.25}>
      <motion.path
        d="M4.5 12.75l6 6 9-13.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        initial={false}
        animate={{
          pathLength: active ? 1 : 0,
          opacity: active ? 1 : 0,
        }}
        transition={{
          pathLength: { type: 'spring', duration: 0.45, bounce: 0 },
          opacity: { duration: 0.1 },
        }}
      />
    </svg>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Updating `useState` inside `onPointerMove` or `useScroll` listener | Triggers 60–120 React tree reconciliations per second, spiking CPU and dropping frame rate on mobile. | Write coordinates into `useMotionValue` (`x.set(...)`) and derive styles via `useTransform` / `useMotionTemplate`. |
| Using `layout` on an accordion card while keeping `rounded-xl` only in CSS | During FLIP scale projection, corners warp into ovals and child text stretches squished until the transition ends. | Pass numeric `style={{ borderRadius: 12 }}` to the `motion.div` and add `layout="position"` on inner text headers. |
| Mixing `<motion.div>` inside `<LazyMotion strict>` | Pulls the full monolithic Motion feature bundle back into the client chunk. | Keep `strict` enabled on `<LazyMotion>` so accidental `motion.*` imports throw immediately during development. |
| Unbounded `staggerChildren: 0.08` across a 100-item grid | Item 100 waits **8 full seconds** before appearing on screen. | Cap total stagger duration (`Math.min(index * 0.03, 0.35)`) or animate only visible viewport rows. |

## Verification Checklist
- [ ] React DevTools Profiler confirms `0` component re-renders while dragging or moving the pointer across `MotionValue` surfaces.
- [ ] Bundle analyzer confirms `domAnimation` / `domMax` split cleanly when `<LazyMotion strict>` is active.
- [ ] Morphing `layout` / `layoutId` containers preserve crisp circular corners and undistorted child typography throughout mid-flight frames.
- [ ] `MotionConfig reducedMotion="user"` disables 3D tilt/parallax motion cleanly when OS reduced-motion is enabled.
