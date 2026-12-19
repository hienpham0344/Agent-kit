---
name: game-ui-design
description: "Use when designing game HUDs and menus for controllers, TVs and handhelds. Choose diegetic, spatial or overlay layers, map 2D focus navigation and input glyphs, set safe zones and check readability and accessibility during play."
---

# Game UI & HUD Systems Design

## Overview
Production game UI architecture combining the instant readability of competitive esports HUDs, the tactile clarity of console/handheld interfaces (Nintendo / Steam Deck), and immersive diegetic world integration (*Dead Space*, *Metroid Prime*, *Persona 5*). Game UI is the invisible bridge between player intent and simulation response: every pixel of viewport chrome is borrowed from the game world and must earn its screen space.

## Core Design Principles
1. **Clarity in Chaos**: Critical survival, cooldown, threat-direction, and ammo signals must parse in `< 150ms` via silhouette, motion, and high-contrast value separation during peak combat particle noise.
2. **Every Element Earns Its Pixels**: Keep persistent HUD coverage `<= 15–20%` of the viewport. Auto-hide full health/stamina bars out of combat when contextually safe; push lore, deep stats, and inventory trees into pause/drawer layers.
3. **Controller-First Architecture**: If a menu tree navigates effortlessly on a D-pad / analog stick with unmistakable focus states and bumper (`LB`/`RB`) tab cycling, mouse and touch adaptation becomes straightforward; the reverse almost always fails.
4. **Animation is State Communication**: Use motion to signal damage direction, resource depletion, parry windows, cooldown readiness, and reward cadence — never idle decorative loops that mimic threat alerts in peripheral vision.
5. **Hardware & Safe-Zone Reality**: Respect `5%` title-safe / `3.5%` action-safe overscan margins on 4K living-room TVs (`10-foot` viewing distance), notches/home-bars on mobile (`env(safe-area-inset-*)`), and `1280x800` readability on handhelds (`Steam Deck` / `Switch`).

## Architecture & Subsystem Taxonomy

### 1. Four-Space Game Interface Matrix
| Space Layer | Lives In World? | Lives In Story? | Canonical Use Cases | Readability Guardrail |
| :--- | :---: | :---: | :--- | :--- |
| **Non-Diegetic** | No (2D screen plane) | No | Health/mana bars, minimap, hotbars, score, subtitles | Anchor to safe-zone edges; separate from scene via dark rim/drop-shadow backing. |
| **Diegetic** | Yes (3D world space) | Yes | Suit spine rig, weapon ammo counter LCD, cockpit gauges | Maintain camera framing & fallback contrast when world lighting goes pitch-dark. |
| **Spatial** | Yes (3D world space) | No | Floating enemy health bars, interact `[E]` prompts, waypoint chevrons | Clamp scale across distance, occlude or fade at screen center aim reticle, avoid label overlap. |
| **Meta** | No (2D screen plane) | Yes | Low-health vignette pulse, directional hit-indicator arcs, frost/poison lens | Keep center reticle unobstructed and expose intensity sliders for photosensitive players. |

### 2. Multi-Device Viewing Distance & Typography Budgets
- **10-Foot Living Room TV (1080p/4K reference `1920x1080` virtual canvas)**:
  - Minimum body/tooltip text: **`22–24px`** equivalent (`>= 28px` on Steam Deck `1280x800` scaled down if rendered on 1080p virtual space).
  - Never rely on `1px` hairlines or low-contrast translucent grey text over moving skyboxes; use `>= 2px` crisp strokes or `70–85%` dark backing plates.
- **Mobile Portrait / Landscape Touch**:
  - Primary thumb combat buttons: **`56–72px`** hit targets with `>= 12px` deadzone separation in bottom outer thumb arcs.

### 3. Controller-First Focus & Dynamic Input Glyph Architecture
```ts
// ui/input-device-arbiter.ts
export type ActiveInputMode = 'gamepad' | 'keyboard-mouse' | 'touch';

export interface FocusNode {
  id: string;
  rect: DOMRect;
  disabled?: boolean;
}

/**
 * Spatial 2D D-pad navigation solver: scores candidate focus targets inside a 90-degree
 * directional cone using primary-axis distance + weighted cross-axis penalty.
 */
export function resolveNextSpatialFocus(
  current: FocusNode,
  candidates: FocusNode[],
  dir: 'up' | 'down' | 'left' | 'right',
): FocusNode | null {
  const cx = current.rect.left + current.rect.width / 2;
  const cy = current.rect.top + current.rect.height / 2;
  let best: { node: FocusNode; score: number } | null = null;

  for (const node of candidates) {
    if (node.id === current.id || node.disabled) continue;
    const nx = node.rect.left + node.rect.width / 2;
    const ny = node.rect.top + node.rect.height / 2;
    const dx = nx - cx;
    const dy = ny - cy;

    const primary =
      dir === 'right' ? dx : dir === 'left' ? -dx : dir === 'down' ? dy : -dy;
    const cross = dir === 'left' || dir === 'right' ? Math.abs(dy) : Math.abs(dx);

    if (primary <= 4 || cross > primary * 1.15) continue;
    const score = primary + cross * 2.4;
    if (!best || score < best.score) best = { node, score };
  }

  return best?.node ?? null;
}
```

- **Hysteresis on Input Glyph Switching**: Switch button prompt glyphs (`[A]` / `[Cross]` <-> `[E]` / `[LMB]`) immediately on discrete button/key press, but apply a **`15%` analog stick deadzone** and **`12px` mouse movement threshold** so desk vibration or stick drift never flickers prompt icons every frame.
- **Hold-to-Confirm on Destructive Actions**: Require a `600–900ms` radial fill hold (`Hold [X] to Dismantle Legendary`) with audio pitch escalation and instant cancellation on release.

### 4. Contextual HUD State Machine & Trailing Damage Bar Pattern
```ts
// ui/hud-visibility-machine.ts
export type CombatHudPhase = 'exploration-minimal' | 'combat-active' | 'critical-danger' | 'cinematic-hidden';

export interface VitalBarTelemetry {
  currentHp: number;
  trailingChipHp: number; // Delays 450ms behind currentHp so burst damage magnitude reads instantly
  maxHp: number;
  inCombat: boolean;
  secondsSinceLastDamage: number;
}

export function resolveHudPhase(state: VitalBarTelemetry, cutsceneActive: boolean): CombatHudPhase {
  if (cutsceneActive) return 'cinematic-hidden';
  const hpRatio = state.currentHp / Math.max(1, state.maxHp);
  if (hpRatio <= 0.25) return 'critical-danger';
  if (state.inCombat || hpRatio < 0.99 || state.secondsSinceLastDamage < 4.5) {
    return 'combat-active';
  }
  return 'exploration-minimal';
}

export function stepTrailingChipHp(currentHp: number, chipHp: number, dtSeconds: number, holdRemaining: number): number {
  if (currentHp >= chipHp) return currentHp;
  if (holdRemaining > 0) return chipHp;
  return Math.max(currentHp, chipHp - 140 * dtSeconds);
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Virtual mouse cursor driven by analog stick for grid inventories | Sluggish selection speed and overshoot frustration compared to discrete D-pad snapping. | Build deterministic 2D grid/list focus snapping with wrap-around rules and `LB`/`RB` category jumps. |
| Red-vs-green-only team/rarity/debuff coding | Unreadable for deuteranopia/protanopia (~8% of male players) and washed out under colored biome lighting. | Double-encode every state with distinct **iconography/silhouette** (`skull`, `shield`, `chevron`) + customizable team palette presets. |
| Subtitles without speaker labels, background box, or size scaling | Dialogue vanishes over bright snow/explosion scenes and excludes deaf/hard-of-hearing players. | Default subtitles ON (or prompt on first boot), support `Small/Medium/Large`, speaker tags, and adjustable dark backdrop opacity. |
| Damage numbers & level-up banners spawning directly over the crosshair | Blinds player to enemy telegraph animations during active firefights, causing unfair hits. | Offset floating combat text radially outside a central `120px` reticle exclusion zone and prioritize boss telegraphs above loot popups. |

## Domain Reference System
Ground detailed pattern creation, failure diagnosis, and playtest audits in this skill's companion reference files:
- **Creation & Component Blueprints**: Consult **`references/patterns.md`** for genre-specific HUD, inventory, minimap, and radial menu patterns.
- **Failure Diagnosis**: Consult **`references/sharp_edges.md`** to identify subtle production pitfalls across devices and control schemes.
- **Objective Review Gate**: Consult **`references/validations.md`** to audit screen budgets, legibility, and controller/accessibility compliance.

## Verification Checklist
- [ ] Grayscale + `50%` thumbnail squint test: primary health, active ability cooldowns, and current objective remain legible within 1 second.
- [ ] Every menu screen remembers focus position when drilling into a sub-screen and pressing `B` / `Circle` / `Escape` to back out.
- [ ] Safe-zone overlay (`5%` inset) and `1280x800` handheld viewport test show zero clipped prompts or unreadable `< 18px` micro-text.
- [ ] Accessibility settings expose HUD scale (`80%–130%`), subtitle background opacity, colorblind silhouettes, and screen-shake reduction.
