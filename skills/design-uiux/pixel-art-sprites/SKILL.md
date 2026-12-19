---
name: pixel-art-sprites
description: "Use to create pixel-art character sprites, low-frame animation cycles and seamless tilesets. Check silhouettes at native scale, build limited hue-shifted palettes, align atlas pivots and frame timings, and map terrain with 4-bit autotiling."
---

# Pixel Art Sprite, Palette & Tileset Engineering

## Overview
Production craft discipline for **pixel-art character sprites, limited color palettes, low-frame gameplay animations, and seamless autotiling sprite sheets**. Pixel art is not "low-resolution drawing" — it is deliberate cluster engineering where every single pixel acts as both silhouette structure and lighting information at `1x` native resolution.

## Core Craft Laws
1. **1x Silhouette First**: If a character, enemy, pickup, or hazard cannot be identified instantly as a solid 1-color silhouette at `1x` native size (`16x16` or `32x32`), internal shading will never rescue it. Exaggerate head/limb proportions and negative space between weapons and torsos.
2. **Cluster Placement Over Noisy Single Pixels**: Group neighboring pixels of identical color into intentional shapes (`clusters`). Stray isolated "orphan pixels" read as shimmering visual noise once a sprite starts moving across tiles.
3. **Hue-Shifted Limited Palettes**: Never build color ramps by simply sliding lightness up and down on a static hue (which looks chalky in highlights and muddy grey in shadows). Shift shadows toward **cooler, slightly higher-saturation blues/purples** and shift highlights toward **warmer yellows/cyans**.
4. **Top-Left Directional Light (Zero Pillow Shading)**: Commit to a single directional light source (typically `top-left` at 45°). Never shade concentric rings from bright center to dark edges ("pillow shading"), which flattens forms into lifeless plastic blobs.
5. **Fewer, Punchier Frames**: A snappy 4-to-6 frame run or 3-frame sword slash with a bold `1-frame smear` and `2-frame recovery hold` outperforms a floaty, evenly timed 12-frame interpolated cycle.

## Production Standards & Blueprints

### 1. Canvas Grid Scale & Line-Art Hygiene
| Native Grid | Archetype Fit | Proportion & Outline Rule |
| :--- | :--- | :--- |
| **`16x16`** | Classic NES/GBC platformers, roguelike items, status icons | `1–2px` eyes, iconic head/weapon silhouette (`50%` head ratio), selective dark colored outline (`sel-out`) so outline pixels don't eat interior volume. |
| **`24x24` – `32x32`** | 16-bit SNES/GBA action RPGs, expressive indie platformers | Clear limb separation, `3–4` shade ramp per material, readable hand/foot contact pixels, sub-pixel `1px` breathing idle shifts. |
| **`48x48` – `64x64`** | Bosses, fighting-game portraits, detailed metroidvania leads | Planar muscle/cloth folds defined by large value clusters — resist over-rendering noisy micro-textures. |

- **Eliminate Jaggies & Doubles**: Curve slopes must progress monotonically (`4 -> 2 -> 1 -> 1 -> 2 -> 4` pixels). An abrupt `3 -> 1 -> 2` sequence creates a visible **jaggy** kink. Trim `90°` corner staircase "L-doubles" down to crisp diagonal 1-pixel corner touches.
- **Avoid Banding**: Never align shading boundaries parallel to the outline at identical pixel steps ("staircase hugging"), which exposes the underlying square grid.

### 2. Hue-Shifted 4-Step Material Ramp Blueprint
```ts
// art/palette-ramps.ts
export interface PixelColorRamp {
  material: string;
  outline: string;   // Deep cool shadow (replaces harsh #000000 interior lines)
  shadow: string;    // Cool hue-shifted shade
  midtone: string;   // Base local material color
  highlight: string; // Warm hue-shifted specular/top-left plane
}

export const HERO_PALETTE_16: Record<string, PixelColorRamp> = {
  cobaltTunic: {
    material: 'Hero Tunic',
    outline: '#18142c',   // Hue ~250° (violet-navy)
    shadow: '#26316e',    // Hue ~232°
    midtone: '#3b66b8',   // Hue ~219°
    highlight: '#6cb9e8', // Hue ~200° (warmed toward cyan-sky)
  },
  brassArmor: {
    material: 'Pauldron Trim',
    outline: '#361c24',   // Hue ~342° (deep plum-brown)
    shadow: '#7a3e26',    // Hue ~17°
    midtone: '#c9812c',   // Hue ~32°
    highlight: '#f5d56e', // Hue ~46° (warm sunlit gold)
  },
};
```

### 3. Gameplay Animation Timing & Sprite-Sheet Atlas Contract
| State | Frames | Frame Durations (`ms`) | Key Pose Choreography |
| :--- | :---: | :--- | :--- |
| **Idle** | `4` | `[240, 220, 240, 220]` | Feet locked on baseline; `1px` chest/head delayed bob + cape/hair secondary follow-through. |
| **Run** | `6` | `[85, 75, 95, 85, 75, 95]` | Contact (low) -> Passing -> High-point push-off per stride; opposite arm swing. |
| **Attack** | `4` | `[55, 45, 110, 90]` | Coiled anticipation (`55ms`) -> wide white/highlight **smear arc** (`45ms`) -> impact hold (`110ms`) -> settle (`90ms`). |
| **Hit Stun** | `2` | `[50, 90]` | Solid white/cream silhouette flash (`50ms`) -> `-2px` knockback recoil pose (`90ms`). |

```json
{
  "meta": {
    "image": "hero-32x32-sheet.png",
    "tileWidth": 32,
    "tileHeight": 32,
    "extrudeMarginPx": 1,
    "pivot": { "x": 16, "y": 31 }
  },
  "animations": {
    "idle": { "row": 0, "frames": 4, "durationsMs": [240, 220, 240, 220], "loop": true },
    "run": { "row": 1, "frames": 6, "durationsMs": [85, 75, 95, 85, 75, 95], "loop": true },
    "slash": { "row": 2, "frames": 4, "durationsMs": [55, 45, 110, 90], "loop": false, "hitFrame": 1 }
  }
}
```

### 4. Cardinal 4-Bit Autotile Bitmask Solver (`16-Tile` Terrain Set)
```ts
// art/autotile-bitmask.ts
export type SolidPredicate = (gx: number, gy: number) => boolean;

/**
 * Computes a 4-bit cardinal neighbor mask (0..15) mapping seamlessly to a 16-tile
 * terrain strip: North=1, East=2, South=4, West=8.
 * Exposed top edges (North bit === 0) automatically select grass/snow cap variants.
 */
export function computeCardinalTileMask(gx: number, gy: number, isSolid: SolidPredicate): number {
  let mask = 0;
  if (isSolid(gx, gy - 1)) mask |= 1; // North
  if (isSolid(gx + 1, gy)) mask |= 2; // East
  if (isSolid(gx, gy + 1)) mask |= 4; // South
  if (isSolid(gx - 1, gy)) mask |= 8; // West
  return mask;
}

export function maskToAtlasCoords(mask: number, tileSize = 16, columns = 4): { sx: number; sy: number } {
  return {
    sx: (mask % columns) * tileSize,
    sy: Math.floor(mask / columns) * tileSize,
  };
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Mixing pixel sizes ("Mixels" — scaling a `16x16` sword by `1.5x` next to a `1x` character) | Destroys visual cohesion instantly; fat `2x2` texels clash against crisp `1x1` grid art. | Author every asset at a unified world pixel density (`1 world texel = 1 integer screen multiplier`) and draw larger props on larger native grids (`48x48`). |
| Soft alpha gradients & automated bilinear anti-aliasing around outer sprite edges | Creates dirty grey halos when composited over dark dungeons vs. bright grass tiles. | Enforce binary `0%` or `100%` alpha on outer silhouettes (reserve internal manual AA strictly inside bounded clusters). |
| Checkerboard `50%` dithering across tiny `16x16` or `32x32` characters | Reads as noisy sandpaper texture and flickers violently during sprite motion. | Reserve dithering for large static backgrounds or retro sky gradients; shade sprites with clean flat value clusters. |
| Authoring a single `16x16` tile in isolation without testing a `3x3` tiled grid | High-contrast edge pebbles repeat as obvious vertical/horizontal grid seams across floors. | Paint and preview tiles inside a live `3x3` repeating wrap canvas, keeping high-contrast details off tile borders. |

## Domain Reference System
Ground detailed sprite creation, visual debugging, and QA checks in the companion reference files:
- **Creation Patterns**: Consult **`references/patterns.md`** for character, tileset, palette, and animation blueprints.
- **Sharp Edges & Pitfalls**: Consult **`references/sharp_edges.md`** to diagnose jaggies, banding, pillow shading, and engine bleeding bugs.
- **Validation Rules**: Consult **`references/validations.md`** for objective pixel-cluster, palette-count, and atlas checks.

## Verification Checklist
- [ ] All frames share an identical bottom-center foot **pivot baseline** (`y = height - 1`) so characters never jitter vertically when switching states.
- [ ] `1x` native zoom silhouette check and `3x3` seamless tile-repeat check pass with zero orphan pixels, jaggies, or grid seams.
- [ ] Total palette stays tightly bounded (`<= 16–32` shared colors) with deliberate cool-shadow to warm-highlight hue shifting.
- [ ] Sprite-sheet PNG exports in indexed/lossless RGBA8 without WebP/JPEG lossy color smearing.
