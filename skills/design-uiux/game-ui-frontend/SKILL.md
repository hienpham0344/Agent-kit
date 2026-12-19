---
name: game-ui-frontend
description: "Use to implement DOM HUDs and menus over Canvas or WebGL browser games. Keep the playfield visible, style overlays with CSS theme tokens, isolate menu input from pointer lock and throttle simulation updates to the UI."
---

# Browser Game UI Frontend (Canvas/WebGL + DOM HUD Architecture)

## Overview
Use this skill whenever a browser game (2D HTML5 Canvas, Three.js, React Three Fiber, Babylon.js, or PixiJS) requires a visible interface layer. The goal is **never** to produce a generic SaaS admin dashboard over a canvas — it is to engineer a responsive, thematic, low-chrome game interface layer that protects the playable viewport and coordinates cleanly with camera and pointer-lock controls.

Default architecture split: **render the simulation world in `<canvas>` / WebGL, and render text-heavy HUDs, menus, inventories, and dialogs in a layered DOM overlay.**

## Core Frontend Standards
1. **Establish Visual Direction Before Coding**:
   - Lock down genre fantasy, diegetic material language (parchment, tactical hologram, CRT phosphor, brushed steel), display + HUD numeric typography (`tabular-nums`), semantic CSS custom properties, and motion tone.
2. **Protect the Playfield First (Especially in 3D)**:
   - The initial screen must feel playable within seconds — never open lore, controls, inventory, and quest panels simultaneously on boot.
   - Keep persistent desktop HUD coverage `<= 20–25%` of the viewport (`<= 15–20%` on mobile via collapsed chips/drawers).
   - Keep the **center aim/character zone** and **lower-middle movement corridor** completely clear during normal gameplay.
   - Default to **one** primary persistent HUD cluster (health/stamina/ammo) and at most **one** compact secondary edge strip (objective/minimap), deferring deep surfaces behind `[Tab]` / `[Esc]` drawers.
3. **Readable Overlays Over High-Motion Scenes**:
   - Never float raw unbacked text over a moving 3D skybox. Combine subtle dark vignette/plate backing, crisp inner border rim highlights, text-shadow/stroke separation, and restrained blur (`<= 1–2` bars to preserve GPU frame budget).
4. **Explicit Camera, Pointer-Lock & Input Mode Gating**:
   - Root HUD overlay container must set `pointer-events: none` so mouse look/aim passes directly to `<canvas>`, while interactive HUD buttons/drawers opt in explicitly with `pointer-events: auto`.
   - Opening any modal, pause screen, or inventory drawer must atomically release `document.exitPointerLock()`, suspend gameplay camera/fire inputs, and trap/manage keyboard/gamepad focus.

## Production Implementation Blueprints

### 1. Pass-Through DOM HUD Shell & Theme Token Layer
```css
/* styles/game-hud.css */
:root {
  --hud-safe-top: max(16px, env(safe-area-inset-top));
  --hud-safe-right: max(16px, env(safe-area-inset-right));
  --hud-safe-bottom: max(16px, env(safe-area-inset-bottom));
  --hud-safe-left: max(16px, env(safe-area-inset-left));

  --hud-plate: oklch(0.14 0.02 255 / 0.78);
  --hud-border: oklch(0.78 0.09 210 / 0.35);
  --hud-ink: oklch(0.96 0.01 240);
  --hud-vital: oklch(0.65 0.21 25);
  --hud-accent: oklch(0.76 0.15 195);
}

.game-stage {
  position: relative;
  width: 100dvw;
  height: 100dvh;
  overflow: hidden;
  user-select: none;
  touch-action: none;
}

.game-hud-overlay {
  position: absolute;
  inset: 0;
  padding: var(--hud-safe-top) var(--hud-safe-right) var(--hud-safe-bottom) var(--hud-safe-left);
  pointer-events: none; /* Let canvas receive aim/orbit drag uninterrupted */
  display: grid;
  grid-template-rows: auto 1fr auto;
}

.hud-interactive {
  pointer-events: auto;
}
```

### 2. Zero-60fps-Rerender Simulation -> DOM HUD Bridge & Input Arbiter
```tsx
// ui/game-hud-layer.tsx
'use client';

import * as React from 'react';

export type UIInputMode = 'gameplay' | 'modal';

export interface HudSnapshot {
  hp: number;
  maxHp: number;
  objective: string;
  interactPrompt: string | null;
}

/**
 * Publishes simulation changes to React HUD only when quantized HUD values actually change,
 * preventing 60/120Hz WebGL rAF loops from triggering React tree reconciliations every frame.
 */
export class HudBridge {
  private snapshot: HudSnapshot = { hp: 100, maxHp: 100, objective: 'Reach the beacon', interactPrompt: null };
  private listeners = new Set<() => void>();
  getSnapshot = () => this.snapshot;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  publishFromFrame(next: HudSnapshot) {
    const prev = this.snapshot;
    if (Math.ceil(prev.hp) === Math.ceil(next.hp) && prev.maxHp === next.maxHp &&
        prev.objective === next.objective && prev.interactPrompt === next.interactPrompt) return;
    this.snapshot = { ...next, hp: Math.ceil(next.hp) };
    for (const listener of this.listeners) listener();
  }
}

export function GameHudOverlay({
  bridge, canvasRef, mode, onModeChange,
}: {
  bridge: HudBridge;
  canvasRef: React.RefObject<HTMLCanvasElement | null>;
  mode: UIInputMode;
  onModeChange: (mode: UIInputMode) => void;
}) {
  const hud = React.useSyncExternalStore(bridge.subscribe, bridge.getSnapshot, bridge.getSnapshot);
  const hpPct = Math.max(0, Math.min(100, (hud.hp / Math.max(1, hud.maxHp)) * 100));

  const toggleInventory = React.useCallback(() => {
    if (mode === 'gameplay') {
      if (document.pointerLockElement) document.exitPointerLock();
      onModeChange('modal');
    } else {
      onModeChange('gameplay');
      canvasRef.current?.focus();
    }
  }, [canvasRef, mode, onModeChange]);

  return (
    <div className="game-hud-overlay">
      <header className="flex items-start justify-between gap-4">
        <div role="meter" aria-label="Hull integrity" aria-valuenow={hud.hp} aria-valuemin={0} aria-valuemax={hud.maxHp}
          className="w-56 rounded-sm border border-[var(--hud-border)] bg-[var(--hud-plate)] p-2.5 text-[var(--hud-ink)]">
          <div className="flex justify-between text-xs font-semibold uppercase tracking-wider tabular-nums">
            <span>Integrity</span><span>{hud.hp}/{hud.maxHp}</span>
          </div>
          <div className="mt-1.5 h-2 overflow-hidden bg-black/50">
            <div className="h-full bg-[var(--hud-vital)] transition-[width] duration-150" style={{ width: `${hpPct}%` }} />
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-sm border border-[var(--hud-border)] bg-[var(--hud-plate)] px-3 py-1.5 text-xs text-[var(--hud-ink)]">
            {hud.objective}
          </span>
          <button type="button" onClick={toggleInventory}
            className="hud-interactive min-h-9 rounded-sm border border-[var(--hud-border)] bg-[var(--hud-plate)] px-3 py-1.5 text-xs font-semibold text-[var(--hud-accent)]">
            {mode === 'modal' ? 'Resume [Esc]' : 'Loadout [Tab]'}
          </button>
        </div>
      </header>

      <div className="flex items-end justify-center pb-10">
        {hud.interactPrompt && mode === 'gameplay' && (
          <p className="rounded-sm border border-[var(--hud-border)] bg-[var(--hud-plate)] px-3.5 py-1.5 text-sm font-medium text-[var(--hud-ink)]">
            {hud.interactPrompt}
          </p>
        )}
      </div>
    </div>
  );
}
```

## Anti-Patterns & Failure Modes
- **Generic SaaS Chrome**: Full-width navbar + multi-card body + full-width footer sitting permanently over a 3D scene.
- **Unthrottled 60fps React `setState` in `requestAnimationFrame`**: Re-rendering React DOM trees every WebGL frame causes GC pauses and frame-time spikes; quantize and gate updates via an external store (`HudBridge`) or direct CSS variable writes (`el.style.setProperty('--cooldown', ...)`).
- **Input Bleed Under Menus**: Clicking an inventory slot fires the player's weapon or drags the 3D orbit camera because `UIInputMode` did not gate gameplay listeners or release pointer-lock.
- **Canvas-Only Text UI**: Drawing multi-line quests, localization, and settings sliders on `<canvas>` instead of crisp, responsive, accessible DOM elements.

## Verification Checklist
- [ ] Screenshots during active traversal read clearly as a game world first (`>= 75–80%` unobstructed playfield).
- [ ] Clicking/dragging empty playfield controls the game camera smoothly (`pointer-events: none` on HUD root), while HUD buttons respond on first click/tap (`pointer-events: auto`).
- [ ] Opening pause/inventory modals cleanly exits pointer-lock, halts weapon/camera input bleed, and restores canvas focus on resume.
- [ ] Desktop (`1920x1080`) and mobile landscape/portrait safe areas render with zero clipped meters or accidental browser text selection/pinch-zoom (`user-select: none; touch-action: none`).
