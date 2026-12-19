---
name: pixel-platformer-craft
description: "Use when building a 2D HTML5 Canvas pixel platformer. Snap drawing to integer pixels, bake sprite slices into animation frames and build a compact DOM HUD with touch controls, stepped 16-bit RPG borders and readable Vietnamese diacritics."
---

# Pixel Platformer Craft (HTML5 Canvas + 16-Bit Retro DOM UI)

## Overview
Practical engineering craft rules for **2D HTML5 Canvas pixel-art platformers** and **16-bit retro RPG DOM interfaces**. Pair this skill with `pixel-art-sprites`, `game-ui-design`, and `game-ui-frontend` to eliminate subpixel blur, tile seam shimmering, floaty CSS tweening on retro sprites, clipped Vietnamese/Unicode diacritics, and playfield-occluding HUD overlays.

## Core Craft Rules

### 1. Crisp Integer Pixel Rendering Pipeline
- **Resize-Safe Canvas Context Discipline**: Set `ctx.imageSmoothingEnabled = false` on **both** the main gameplay `<canvas>` and every offscreen baking buffer. Resizing a canvas (`canvas.width = w`) resets 2D context state to browser defaults — always re-apply `ctx.imageSmoothingEnabled = false` immediately after every resize.
- **Float Physics, Integer Draw Snapping**: Simulate actor positions and velocities in floating-point (`x, y, vx, vy`) with `dt` clamping (`Math.min(dt, 0.05)`) for frame-rate independence, but snap camera offsets (`camX = Math.round(rawCamX)`) and every `ctx.drawImage(img, Math.round(x - camX), Math.round(y - camY))` call to **integers** so tile seams never shimmer.
- **Zero Subpixel Rotation**: Never invoke `ctx.rotate(0.08)` on low-res pixel sprites for run lean or hit recoil — subpixel rotation mangles pixel grids into jagged stair-stepping. Create lean/recoil by shifting upper-body slices by `±1px` horizontally on an integer offscreen buffer.
- **Integer CSS Viewport Scaling**: Apply `image-rendering: pixelated; image-rendering: crisp-edges;` on `<canvas>` and pixel `<img>` tags, preferring integer display zoom factors (`2x`, `3x`, `4x` of a `320x180` or `480x270` virtual resolution).

### 2. Multi-Frame Sprite Animation & Procedural Slice Baking
- **Frame Budget & Game-Feel Rhythm**:
  - **Idle (`2–4` frames, `220–300ms`/frame)**: Planted feet on ground baseline; `1px` vertical torso/head breathing bob + subtle prop shift.
  - **Walk / Run (`6` frames, `80–115ms`/frame)**: Contact -> Passing -> High-Point stride alternation with `1–2px` double-bounce head curve.
  - **Jump / Apex / Fall / Squash**: Distinct tucked rise (`vy < -40`), apex hover (`|vy| <= 40`), stretched fall (`vy > 40`), `70ms` landing squash (`+2px` wider / `-2px` shorter anchored to foot baseline + `2–3` integer dust puffs), and turnaround skid frame when input opposes horizontal velocity.
- **Procedural Offscreen Slice Baking**: When given static single-frame PNGs, slice once at asset load time into upper/head, torso/prop, and left/right lower-leg bands onto offscreen integer canvases and cache pre-baked `HTMLCanvasElement` frames keyed by `${state}:${dir}:${frameIdx}`.

### 3. 16-Bit Retro RPG DOM UI & Vietnamese/Unicode Diacritic Safety
- **Stepped Pixel Borders (No Blurry SaaS Pills)**: Replace `border-radius: 9999px` and `backdrop-filter: blur(...)` glassmorphism with crisp 16-bit stepped pixel frames (`box-shadow` integer multi-ring steps, top-left highlight bevels, bottom-right shadow bevels matching the canvas light source).
- **Stepped CSS Keyframes**: Animate DOM badges, quest arrows, and coin glints with `animation-timing-function: steps(4, end)` (never smooth cubic-bezier subpixel float on pixel icons), and give arcade buttons an instant `translateY(2px)` active press depression.
- **Unicode & Vietnamese Diacritic Readability**: Strict `8x8` bitmap fonts frequently clip stacked Vietnamese diacritics (`ấ, ệ, ử, ỗ, ặ`). Pair 16-bit pixel framing with clean, high-x-height Unicode-complete typography (`>= 15px` secondary, `18–22px` dialogue/prompts), generous `line-height: 1.45`, and high-contrast parchment/slate palettes.

## Production Implementation Blueprints

### 1. Integer Virtual-Canvas Scaler & Procedural Sprite-Slice Baker
```ts
// engine/pixel-canvas.ts
export function configureCrispCanvas(
  canvas: HTMLCanvasElement,
  virtualWidth = 480,
  virtualHeight = 270,
): CanvasRenderingContext2D {
  if (canvas.width !== virtualWidth || canvas.height !== virtualHeight) {
    canvas.width = virtualWidth;
    canvas.height = virtualHeight;
  }
  const ctx = canvas.getContext('2d', { alpha: false });
  if (!ctx) throw new Error('2D canvas context unavailable');
  ctx.imageSmoothingEnabled = false;

  const scale = Math.max(
    1,
    Math.floor(Math.min(window.innerWidth / virtualWidth, window.innerHeight / virtualHeight)),
  );
  canvas.style.width = `${virtualWidth * scale}px`;
  canvas.style.height = `${virtualHeight * scale}px`;
  canvas.style.imageRendering = 'pixelated';
  return ctx;
}

/**
 * Bakes a 4-frame integer walk/idle bob strip from a static sprite bitmap at load time
 * without subpixel blurring or per-frame slicing allocations.
 */
export function bakeIntegerIdleFrames(source: HTMLImageElement): HTMLCanvasElement[] {
  const w = source.naturalWidth;
  const h = source.naturalHeight;
  const splitY = Math.floor(h * 0.75); // Upper 75% body bobs; bottom 25% feet stay planted
  const offsets = [0, 1, 1, 0];

  return offsets.map((bobY) => {
    const off = document.createElement('canvas');
    off.width = w;
    off.height = h;
    const octx = off.getContext('2d')!;
    octx.imageSmoothingEnabled = false;
    // Upper body shifted down by integer `bobY` px
    octx.drawImage(source, 0, 0, w, splitY, 0, bobY, w, splitY);
    // Planted feet locked strictly to ground baseline
    octx.drawImage(source, 0, splitY, w, h - splitY, 0, splitY, w, h - splitY);
    return off;
  });
}
```

### 2. 16-Bit Stepped Pixel Frame, Tactile Arcade Button & Unicode-Safe CSS
```css
/* styles/retro-16bit-ui.css */
:root {
  --rpg-bg: #1b2236;
  --rpg-ink: #f7f0dc;
  --rpg-border-dark: #0b0e17;
  --rpg-bevel-light: #566a9e;
  --rpg-bevel-shadow: #101524;
  --rpg-gold: #f2c14e;
}

.pixel-panel-16bit {
  background: var(--rpg-bg);
  color: var(--rpg-ink);
  border: 2px solid var(--rpg-border-dark);
  box-shadow:
    inset 2px 2px 0 var(--rpg-bevel-light),
    inset -2px -2px 0 var(--rpg-bevel-shadow),
    0 0 0 2px var(--rpg-bevel-light),
    0 4px 0 2px var(--rpg-border-dark);
  padding: 12px 16px;
  font-size: 16px;
  line-height: 1.45; /* Prevents clipping stacked Vietnamese diacritics (ấ, ệ, ử, ặ) */
}

.pixel-btn-arcade {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 40px;
  padding: 8px 16px;
  background: var(--rpg-gold);
  color: #181410;
  font-weight: 700;
  border: 2px solid var(--rpg-border-dark);
  box-shadow: inset 2px 2px 0 #fff1b8, 0 4px 0 var(--rpg-border-dark);
}

.pixel-btn-arcade:active {
  transform: translateY(2px);
  box-shadow: inset 2px 2px 0 #fff1b8, 0 2px 0 var(--rpg-border-dark);
}

@keyframes quest-arrow-step {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
}

.pixel-step-bob {
  animation: quest-arrow-step 640ms steps(2, end) infinite;
}
```

### 3. Protect the Platforming Corridor & Multi-Touch Mobile Controls
- **Top Safe-Zone HUD (`<= 20%` viewport)**: Anchor hearts/coins/timer to a compact top bar so the center and lower-middle jump arcs remain 100% unobstructed.
- **Simultaneous Run + Jump Pointer Capture**: On touch devices (`pointer: coarse`), bind virtual D-pad (`Left`/`Right`) and action (`Jump`) buttons via `PointerEvent` (`pointerdown` / `pointerup` / `pointercancel` keyed by `e.pointerId` with `touch-action: none`) so holding Right thumb-move while tapping Jump with the other thumb never drops directional input.

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Forgetting to reset `ctx.imageSmoothingEnabled = false` on window resize | First window resize silently restores bilinear filtering, turning crisp pixel art blurry. | Re-apply `ctx.imageSmoothingEnabled = false` inside the canvas resize handler every time. |
| Drawing tiles at fractional camera coordinates (`x - 14.37`) | Adjacent `16x16` tiles round inconsistently, flashing `1px` background gaps during camera pan. | Round `camX`/`camY` once per frame and round actor screen coordinates at `drawImage` time. |
| Using `ease-in-out` float animations or `border-radius: 999px` pills over pixel art | Subpixel motion and modern SaaS rounded pills clash visibly against integer pixel worlds. | Use stepped pixel frames (`2px–4px` `box-shadow` bevels) and `steps(2..4, end)` CSS keyframes. |

## Verification Checklist
- [ ] Resizing the browser window maintains sharp nearest-neighbor pixels (`imageSmoothingEnabled === false`) with zero tile seam cracks during camera scroll.
- [ ] Hero displays distinct idle breathing, multi-frame walk stride, jump/fall poses, and integer landing squash anchored to a stable foot baseline.
- [ ] Vietnamese/Unicode strings (`"Nhảy qua vực thẳm — Chọn đáp án đúng!"`) render with zero clipped top/bottom diacritics (`line-height >= 1.4`).
- [ ] Persistent HUD leaves `>= 80%` of the playfield clear, and mobile multi-touch supports holding Run + tapping Jump concurrently.
