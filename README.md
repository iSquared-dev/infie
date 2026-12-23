# Infie

Infie 3D form assets and 3D-printable designs for [The iSquared Project (i²)](https://isquared.dev).

Infie is iSquared’s project-management agent. Her four forms are **Mist**, **Glyph**, **Surge**, and **Compile**. This repository turns her companion-model geometry into collector cards, a 3 mm rod floating display, and a magnetic NFC fundraising stand that a single-color Ender 3 can print.

- Project: [https://isquared.dev](https://isquared.dev)
- Prototype: [https://isquared.dev/prototype/](https://isquared.dev/prototype/)

## Previews

### GDC collector cards

| Mist | Glyph |
| --- | --- |
| ![Mist card top](previews/card-mist-top.png) | ![Glyph card top](previews/card-glyph-top.png) |
| ![Mist card angled](previews/card-mist-angled.png) | ![Glyph card angled](previews/card-glyph-angled.png) |

| Surge | Compile |
| --- | --- |
| ![Surge card top](previews/card-surge-top.png) | ![Compile card top](previews/card-compile-top.png) |
| ![Surge card angled](previews/card-surge-angled.png) | ![Compile card angled](previews/card-compile-angled.png) |

### Floating Infie desk display

![Floating Infie stand front](previews/floating-stand-front.png)

![Floating Infie stand angled](previews/floating-stand-angled.png)

![Floating Infie stand top](previews/floating-stand-top.png)

| Figure | Base | Accent | Rod gauge |
| --- | --- | --- | --- |
| ![Figure](previews/infie-floating-figure-angled.png) | ![Base](previews/infie-floating-base-angled.png) | ![Accent](previews/infie-floating-accent-angled.png) | ![Gauge](previews/rod-fit-test-gauge-angled.png) |

### Magnetic NFC fundraising stand

![Magnetic Infie stand front](docs/previews/magnetic-stand-front.png)

![Magnetic Infie stand angled](docs/previews/magnetic-stand-angled.png)

![Hidden magnet cutaway](docs/previews/magnetic-stand-xray.png)

![Magnetic Infie close-up](docs/previews/magnetic-stand-closeup.png)

| Figure | Arch | Base | Magnet gauge | Silver accent |
| --- | --- | --- | --- | --- |
| ![Magnetic figure](previews/infie-mag-figure-angled.png) | ![Arch](previews/infie-mag-arch-angled.png) | ![Magnetic base](previews/infie-mag-base-angled.png) | ![Magnet gauge](previews/magnet-fit-test-gauge-angled.png) | ![Silver accent](previews/infie-mag-silver-accent-angled.png) |

## What is in this repo

| Path | Purpose |
| --- | --- |
| `stl/cards/infie-card-mist.stl` | Mist collector card |
| `stl/cards/infie-card-glyph.stl` | Glyph collector card |
| `stl/cards/infie-card-surge.stl` | Surge collector card |
| `stl/cards/infie-card-compile.stl` | Compile collector card |
| `stl/floating/infie-floating-base.stl` | Display base with `iSquared.dev` and a 3 mm rod socket |
| `stl/floating/infie-floating-figure.stl` | Infie figure derived from her infinity-loop, eye, and tail geometry |
| `stl/floating/infie-floating-figure-front.stl` | Optional print-flat front half |
| `stl/floating/infie-floating-figure-back.stl` | Optional print-flat back half with rod socket |
| `stl/floating/infie-floating-accent.stl` | Snap-on infinity halo |
| `stl/floating/rod-fit-test-gauge.stl` | 3.15 / 3.25 / 3.35 / 3.45 mm hole gauge |
| `stl/magnetic/infie-mag-base.stl` | Magnetic-stand base with NFC pocket, tether bore, and arch mortises |
| `stl/magnetic/infie-mag-arch.stl` | Smooth print-flat portal arch with two hidden stacked magnet slots |
| `stl/magnetic/infie-mag-figure.stl` | Sculpted Infie with a tapered over-under loop, braided tail, and two hidden crest magnet slots |
| `stl/magnetic/infie-mag-silver-accent.stl` | Silver eye caps and energy ribbon for a separate Silk PLA print |
| `stl/magnetic/infie-mag-nfc-cap.stl` | Flush cover for the underside NFC pocket |
| `stl/magnetic/magnet-fit-test-gauge.stl` | 6.15 / 6.25 / 6.35 / 6.45 mm magnet-pocket gauge |
| `docs/MAGNETIC_BUILD_GUIDE.md` | Hidden-magnet pause heights, polarity, BOM, and lift check |
| `assets/forms/infie-geometry.json` | Extracted centerline, eyes, tail, and form details |
| `scripts/generate.py` | Regenerates every STL |
| `scripts/verify_meshes.py` | Watertight / volume / bed checks |
| `scripts/render_previews.py` | Writes the PNG previews |
| `PRINTING.md` | Ender 3 settings, pause heights, and rod assembly |

## Design notes

The printable models are rebuilt from Infie’s real companion geometry: the 192-ring infinity-loop centerline, eye placement, mist-tail spine, Glyph marks, Surge arcs and sparks, and Compile cubes. Cards keep her figure-eight silhouette, lobe eyes, and hanging tail, then add form-specific relief.

Cards are 85 × 55 × 3.0 mm with three Z tiers for manual filament swaps:

- 0.0–1.4 mm dark base
- 1.4–2.2 mm form accent, border, loop, and tail
- 2.2–3.0 mm white `iSquared.dev`, `i²`, form name, eyes, and high-relief loop

The floating edition uses a 3 mm clear acrylic rod. Default sockets are 3.25 mm diameter. Print the gauge first and regenerate with `--socket-diameter` if your rod pack needs a different fit.

The $15 fundraising edition hangs a sculpted 93 mm Infie under a smooth arch. The loop tapers through a true over-under crossover and swells at the crests so two 6 × 3 mm magnets stay hidden, with two stacked pairs inside the arch. The slots stay sealed, so the stand reads as a clean float with a 9 mm air gap. A separate silver accent, or a Dual-Color Teal & Silver Silk print, finishes the eyes and crossing. A 25 mm NTAG215 sticker and 0.20 mm monofilament complete the assembly. Program the tag to `https://isquared.dev/prototype/`. Default slot clearance is 6.25 mm. Build notes are in [docs/MAGNETIC_BUILD_GUIDE.md](docs/MAGNETIC_BUILD_GUIDE.md).

## Regenerate

```bash
python3 -m pip install -r requirements.txt
python3 scripts/generate.py --all
python3 scripts/verify_meshes.py
python3 scripts/render_previews.py
```

Useful generator flags:

```bash
python3 scripts/generate.py --cards --card-width 85 --card-height 55 --min-stroke 0.8
python3 scripts/generate.py --floating --rod-diameter 3.0 --socket-diameter 3.25 --socket-depth 9.5
python3 scripts/generate.py --floating --figure-height 58 --base-width 76
python3 scripts/generate.py --magnetic --magnet-diameter 6.25 --mag-figure-width 83 --mag-tube-diameter 10.4
```

To refresh the extracted geometry from a companion checkout:

```bash
python3 scripts/extract_geometry.py --source /path/to/assets/infie
```

Print settings, pause-at-height layers, bed batching, rod assembly, magnet polarity, NFC programming, and tether tensioning are in [PRINTING.md](PRINTING.md). The magnetic stand’s hidden-slot pauses and 6-magnet BOM are also in [docs/MAGNETIC_BUILD_GUIDE.md](docs/MAGNETIC_BUILD_GUIDE.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
