# Printing Infie on an Ender 3

These files are designed for a stock single-extruder Ender 3:

- 0.4 mm nozzle
- 0.2 mm layer height
- 220 × 220 mm bed
- PLA or PETG
- Manual pause-at-height filament swaps (`M600` or Cura / OrcaSlicer / PrusaSlicer Pause at Height)
- No resin printer and no multi-color hardware required

Print the STLs flat on the bed. Every mesh in this repo sits on Z = 0.

## Shared slicer settings

| Setting | Cards | Floating parts |
| --- | --- | --- |
| Layer height | 0.2 mm | 0.2 mm |
| First layer | 0.2 mm | 0.2 mm |
| Walls | 3 | 3 |
| Top / bottom | 5 / 5 | 5 / 4 |
| Infill | 20% gyroid or grid | 20% |
| Supports | Off | Off for the recommended orientations below |
| Bed adhesion | Skirt, or a 3 mm brim if corners lift | Brim on the base and gauge |
| Nozzle / bed | PLA 200–210 °C / 60 °C | Same |

Use a 0.4 mm line width. Card lettering is drawn at ≥ 0.8 mm stroke so `iSquared.dev`, `i²`, and the form name stay closed on a 0.4 mm nozzle.

## Version 1 — collector cards

Files:

- `stl/cards/infie-card-mist.stl`
- `stl/cards/infie-card-glyph.stl`
- `stl/cards/infie-card-surge.stl`
- `stl/cards/infie-card-compile.stl`

Footprint: **85.0 × 55.0 × 3.0 mm**, 3.0 mm corner radius. No supports.

### Pause-at-height colors

At 0.2 mm layers the card is 15 layers tall.

| Tier | Z range | Layers | Suggested PLA | What appears |
| --- | --- | --- | --- | --- |
| Base | 0.0–1.4 mm | 1–7 | Black or charcoal | Card slab |
| Mid | 1.4–2.2 mm | 8–11 | Form accent | Border, loop, tail, form motif |
| Top | 2.2–3.0 mm | 12–15 | White or light grey | `iSquared.dev`, `i²`, form name, eyes, inner loop |

Pause **after layer 7** (Z = 1.4 mm) and **after layer 11** (Z = 2.2 mm).

Suggested accent colors, matching Infie’s form palette:

- Mist: teal
- Glyph: mint
- Surge: ice cyan
- Compile: aqua

If you print a card in one color, skip the pauses. The relief still reads.

### Cura

1. Extensions → Post Processing → Modify G-Code → Pause at Height
2. Pause at = Layer No.
3. First pause: layer 7, later layers = 0
4. Add a second Pause at Height for layer 11
5. Park the head, swap filament, purge, resume

### OrcaSlicer / PrusaSlicer

1. Right-click the layer slider at 1.4 mm → Add Pause
2. Add a second pause at 2.2 mm
3. Optional: insert a color-change (`M600`) at the same heights if your firmware supports it

### Bed batching

A 220 × 220 mm bed holds **6 cards** in a 2 × 3 grid with about 8 mm gaps:

- X: 8 + 85 + 8 + 85 + 8 = 194 mm
- Y: 8 + 55 + 8 + 55 + 8 + 55 + 8 = 197 mm

Keep the same pause heights for the whole plate. One mixed-form plate still works if every card uses the same three filament colors; otherwise print one form per plate.

Rough numbers per card: about 15–25 minutes and 4–6 g of PLA, depending on infill and speed. A 6-card plate is typically 2–2.5 hours plus two filament swaps. About 500 giveaway cards is roughly 84 plates.

## Version 2 — floating Infie stand

Files:

- `stl/floating/rod-fit-test-gauge.stl`
- `stl/floating/infie-floating-base.stl`
- `stl/floating/infie-floating-figure.stl`
- `stl/floating/infie-floating-accent.stl`
- Optional split halves: `infie-floating-figure-front.stl`, `infie-floating-figure-back.stl`

### 1. Print the rod gauge first

The gauge is a 5-minute print with holes labeled **3.15, 3.25, 3.35, and 3.45 mm**. Slide a scrap of your 3 mm acrylic rod through each hole. The default STLs use **3.25 mm** sockets. If 3.25 mm is tight or sloppy, regenerate:

```bash
python3 scripts/generate.py --floating --socket-diameter 3.35
```

### 2. Base

- Size: **76 × 52 × 12.8 mm** including 0.8 mm raised lettering
- Socket: 3.25 mm diameter, 9.5 mm deep, opening on the top face
- Print with the large flat bottom on the bed
- Optional color pop: pause at **Z = 12.0 mm** (layer 60) and switch to white for `iSquared.dev` and the `i²` mark

The base is intentionally thick so the stand stays planted.

### 3. Figure

The one-piece figure is **about 70 × 61 × 12.4 mm** in print orientation. Print it **on its flattened back**, loop facing up. That orientation needs no supports.

The rod socket is a teardrop hole on the underside, 3.25 mm across and about 9.5 mm deep, aligned with the figure’s center of mass under the crossing. After printing, stand Infie up so the tail points down and the rod enters from below.

If you want an even cleaner loop, print the split halves instead:

1. Print `infie-floating-figure-front.stl` and `infie-floating-figure-back.stl` split-face down
2. The front half has a 1.2 mm alignment pin at the crossing
3. The back half has the matching socket and the rod hole
4. Dry-fit, then glue with CA or epoxy

### 4. Accent halo

Print `infie-floating-accent.stl` flat. It is a 2.2 mm infinity plate with lobe openings. Glue or snap it behind the loop if you want a stronger silhouette.

### 5. Cut and fit the acrylic rod

1. Cut a **3 mm clear acrylic rod** to about **62 mm**. Score with a sharp knife, then snap, or use a fine saw and sand the ends square.
2. Test-fit the rod in the gauge, then in the base and figure sockets.
3. Leave about **40–45 mm** of rod visible between the base top and Infie’s underside so she floats in the requested 35–50 mm range.
4. A drop of CA or acrylic cement in each socket is enough. Do not flood the hole; acrylic cement can craze the rod.
5. Let the glue cure with the stand upright so the figure stays level.

Assembled height is roughly **115–125 mm**, depending on the exposed rod length.

## Checklist

- [ ] Gauge printed and rod fit confirmed
- [ ] Cards sliced at 0.2 mm with pauses at 1.4 mm and 2.2 mm
- [ ] Card lettering previewed in the slicer; no missing walls
- [ ] Base socket opens upward
- [ ] Figure printed on its back
- [ ] Rod length leaves Infie floating 35–50 mm above the base
- [ ] `python3 scripts/verify_meshes.py` still passes after any regeneration
