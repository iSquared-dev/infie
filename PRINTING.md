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

## Version 3 — magnetic NFC fundraising stand

Files:

- `stl/magnetic/magnet-fit-test-gauge.stl`
- `stl/magnetic/infie-mag-base.stl`
- `stl/magnetic/infie-mag-arch.stl`
- `stl/magnetic/infie-mag-figure.stl`
- `stl/magnetic/infie-mag-silver-accent.stl`
- `stl/magnetic/infie-mag-nfc-cap.stl`

This edition uses cheap bulk hardware and a single-color Ender 3. Target BOM is about **$1 per stand**.

### Hardware BOM

| Part | Spec | Approx. cost |
| --- | --- | --- |
| Disc magnets, 6× | 6 mm diameter × 3 mm thick, N48/N52 | $0.30–$0.50 |
| NFC sticker | 25 mm round NTAG215, ~0.3 mm thick | $0.25–$0.40 |
| Invisible tether | 0.20 mm clear monofilament, 4–6 lb | $0.05 |
| CA glue | 1 dab per magnet, tag cover, and arch feet | $0.05 |
| PLA | base + arch + figure + cap + gauge share | $0.20–$0.35 |
| **Total** | | **about $1** |

Sell or pledge the assembled stand at **$15**. Print the magnet gauge before a batch.

### 1. Magnet gauge

The gauge has labeled pockets at **6.15 / 6.25 / 6.35 / 6.45 mm**, each 3.4 mm deep. Drop a 6 × 3 mm magnet into each pocket. The default slots use **6.25 mm**. If that fit is wrong, regenerate:

```bash
python3 scripts/generate.py --magnetic --magnet-diameter 6.35
```

A 6 × 3 mm magnet should drop in with light finger pressure. The pocket entry is chamfered.

### 2. Base

- Size: **148 × 68 × 14.8 mm** including 0.8 mm raised lettering. The base is sized to the wider arch.
- Print with the large flat bottom on the bed
- Optional two-tone: pause at **Z = 14.0 mm** (layer 70) and switch to white for `iSquared.dev` and `i²`
- Two rear mortises accept the arch feet
- Center **1.2 mm** tether bore runs through the deck
- Underside **26.5 mm** NFC well sits behind a **1.2 mm** top wall
- Underside tension-cleat channel and knot well let you pull the monofilament taut

NFC assembly, preferred method:

1. Program a 25 mm NTAG215 sticker to open `https://isquared.dev/prototype/` with NFC Tools or any NTAG215 writer.
2. Flip the base over.
3. Press the sticker into the underside well, adhesive toward the 1.2 mm top wall.
4. Press or glue `infie-mag-nfc-cap.stl` flush into the well. The cap is **26.1 × 1.8 mm**.
5. Tap a phone on the `iSquared.dev` deck and confirm the prototype URL opens.

Optional pause-at-height seal: if you would rather bury the tag mid-print, pause at **Z = 12.6 mm**, set the programmed sticker into a 1.0 mm cavity, resume, and skip the cover disc. The underside pocket plus cap is the more reliable path.

### 3. Arch

Print `infie-mag-arch.stl` **flat on its side**. No supports. Size is about **125.4 × 142.6 × 9.6 mm**. The inner curve is smooth, with no hanging magnet boss.

The two hidden slots sit in the crown above Infie’s loop crests. Each slot is **6.25 × 6.40 × 6.40 mm** and holds **two** stacked 6 × 3 mm magnets. In print pose the slot opens upward in Z so the pair can be dropped in edge-on. After the arch is stood up, the stack is vertical and its flat circular faces point **down** toward Infie.

Pause-at-height:

1. Pause at **Z = 8.2 mm** (**layer 41** at 0.2 mm). Both slots are fully formed and still open.
2. Check polarity before the magnets go in. Stack each pair so the two discs attract, and keep the face that attracts Infie pointing toward the inside of the arch.
3. Drop one stacked pair into each slot, add a tiny dab of CA, and resume. A stock Ender 3 brass nozzle is non-magnetic, so it will not pull the magnets back out.
4. The roof seals both slots by the end of the print.

Then dry-fit the feet into the base mortises and glue them if the snap fit is loose.

### 4. Figure

Print `infie-mag-figure.stl` **on its back**, with the STL back face at **Z = 0**, the tail toward **Y = 0**, and the crests toward high Y. Size is about **93.4 × 81.8 × 14.9 mm**. The loop swells to **10.4 mm** at the crests and tapers to **5.6 mm** through the over-under crossover. There is no stem, cup, knob, or magnet pocket on the outside. Use tree supports under the crossover bridge and the braided tail only.

Each crest has a sealed **6.25 × 3.30 × 6.40 mm** slot. The magnet stands edge-on in the print: its 6 mm diameter spans the slot height, and its 3 mm thickness lies along the standing vertical axis. After Infie is stood up, the flat circular faces point **up** toward the arch.

Use **2 perimeters** and **10–15% gyroid**. Solid volume is about 16.3 cm³; the printed figure plus two magnets should land near **12–16 g**.

Pause-at-height:

1. Pause at **Z = 10.6 mm** (**layer 53** at 0.2 mm). Both crest slots are fully formed and still open.
2. Check polarity. The faces that attract the arch magnets must point toward the crest tops, which become upward after assembly.
3. Drop one magnet into each slot, add a tiny dab of CA, and resume. A brass nozzle will not lift the magnets.
4. The roof seals both slots before the print finishes.

Tail tip: hidden **0.8 mm** pinhole for the 0.20 mm monofilament.

Silver finish, either path:

- Print `infie-mag-silver-accent.stl` in Silver Silk PLA and glue the eye caps and ribbon into the figure recesses, about 0.2 mm clearance.
- Or print the whole figure body in Dual-Color Teal & Silver Silk PLA.

Full assembly notes are in [docs/MAGNETIC_BUILD_GUIDE.md](docs/MAGNETIC_BUILD_GUIDE.md).

### 5. Magnet polarity

Hold the magnets together **before** the pause. Mark the faces that attract. Install each arch/figure pair so those attracting faces point toward each other: arch magnets facing down, Infie magnets facing up. If a pair is reversed, that side will push away and Infie will not hang level.

### 6. Invisible tether and hover gap

1. Tie a small knot in 0.20–0.25 mm clear monofilament and seat it in Infie’s tail recess. A dab of CA on the knot is optional.
2. Drop the free end through the base tether bore.
3. Let the magnets lift Infie.
4. From the underside, pull the line until the air gap between Infie’s crest tops and the arch underside is **9 mm**.
5. Take a turn around the tension cleat, tie off in the knot well, and add a drop of CA.
6. Trim the excess line. The bottom gap under Infie’s tail should land around **30–40 mm**.

Assembled height is about **130–140 mm**.

Print-time notes for one stand, 0.2 mm layers:

- Gauge: ~5 min
- NFC cap: ~5 min
- Figure: ~45–70 min, about 11–14 g at 2 perimeters and 10–15% gyroid
- Arch: ~60–90 min
- Base: ~90–120 min
- Full set: roughly 4 hours

## Checklist

- [ ] Gauge printed and rod fit confirmed
- [ ] Cards sliced at 0.2 mm with pauses at 1.4 mm and 2.2 mm
- [ ] Card lettering previewed in the slicer; no missing walls
- [ ] Base socket opens upward
- [ ] Figure printed on its back
- [ ] Rod length leaves Infie floating 35–50 mm above the base
- [ ] Magnet gauge printed and 6.25 mm pocket fit confirmed
- [ ] Figure paused at Z = 10.6 mm / layer 53 and arch paused at Z = 8.2 mm / layer 41
- [ ] Figure printed on its back, with supports only under the crossover bridge and braided tail
- [ ] Silver accent glued in, or the figure printed in Dual-Color Teal & Silver Silk PLA
- [ ] Attracting magnet faces point toward each other before the prints resume
- [ ] Arch slots each hold a stacked pair of 6 × 3 mm magnets
- [ ] NFC tag programmed to `https://isquared.dev/prototype/` and readable through the base deck
- [ ] Monofilament tensioned to a 9 mm crest-to-arch gap
- [ ] `python3 scripts/verify_meshes.py` still passes after any regeneration
