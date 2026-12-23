# Magnetic Infie stand build guide

This is the v3 fundraising stand: a smooth arch, a clean Infie with no magnet housings, an invisible tether, and an NFC base. The magnets are fully enclosed. Nothing on the outside should show where they sit.

Print on a stock Ender 3: 0.4 mm nozzle, 0.2 mm layers, PLA.

## Hardware

| Part | Spec | Qty |
| --- | --- | --- |
| Disc magnets | 6 mm diameter × 3 mm thick, N48 or N52, same SKU | 6 |
| NFC sticker | 25 mm NTAG215, program to `https://isquared.dev/prototype/` | 1 |
| Tether | 0.20 mm clear monofilament | 1 length |
| Glue | CA, tiny dab per magnet | as needed |

Infie holds **2** magnets, one in each loop crest. The arch holds **4** magnets, stacked as two pairs of two. Use the same 6 × 3 mm discs everywhere.

## Why the discs stand on edge

A 6 × 3 mm disc is magnetized through its 3 mm thickness. The flat circular faces are the poles. When the stand is assembled, those faces must point up on Infie and down on the arch so each pair pulls straight up.

Both parts print flat, so each cavity is a drop-in slot:

| Part | Cavity | What goes in |
| --- | --- | --- |
| `infie-mag-figure.stl` | 6.25 × 3.30 × 6.40 mm | 1 magnet, standing on edge |
| `infie-mag-arch.stl` | 6.25 × 6.40 × 6.40 mm | 2 magnets stacked face to face, standing on edge |

The 6.40 mm print-Z dimension is the drop-in height for the 6 mm diameter. After the part is stood up, the 3.30 mm or 6.40 mm axis is vertical.

## Printed sizes

| File | Size |
| --- | --- |
| `stl/magnetic/infie-mag-figure.stl` | 93.2 × 77.7 × 10.1 mm, print on its back |
| `stl/magnetic/infie-mag-arch.stl` | 125.4 × 142.6 × 9.6 mm, print on its side |
| `stl/magnetic/infie-mag-base.stl` | 148.0 × 68.0 × 14.8 mm |
| `stl/magnetic/infie-mag-nfc-cap.stl` | 26.1 × 26.1 × 1.8 mm |
| `stl/magnetic/magnet-fit-test-gauge.stl` | 56.0 × 16.0 × 5.0 mm |

Infie’s loop is a uniform **10.2 mm** tube. The crest cavities stay inside that tube. Measured wall around each cavity is at least **1.21 mm** on the figure and **1.40 mm** on the arch. There are no crest knobs, cups, or arch bosses.

## Figure print settings

Keep Infie light so the magnets can lift her:

- 2 perimeters
- 10–15% gyroid infill
- 0.2 mm layers
- no supports, back on the bed

Solid volume is about 20.2 cm³, roughly 25 g if printed solid. At 2 perimeters and 12–15% gyroid the printed figure should land near **11–14 g**, plus about **1.3 g** for the two magnets. Target hanging mass is about **12–16 g**.

## Pause-at-height

Print the gauge first. Default slot clearance is **6.25 mm**. The gauge pockets are 6.15 / 6.25 / 6.35 / 6.45 mm.

### Figure

1. Pause at **Z = 8.2 mm**, **layer 41**.
2. Both crest slots are fully formed and still open.
3. Check polarity before the magnets go in. The face that will attract the arch must point toward the crest crown, which becomes upward after Infie is stood up.
4. Drop one magnet into each slot, add a tiny dab of CA, and resume.
5. A stock Ender 3 brass nozzle is non-magnetic, so it will not pull the magnets out.

### Arch

1. Pause at **Z = 8.2 mm**, **layer 41**.
2. Each crown slot takes **two** magnets. Stack them so they attract each other, then drop the pair in standing on edge.
3. The lower face of each stack must attract Infie’s matching crest magnet. That face becomes the downward face after the arch is stood up.
4. Add a tiny dab of CA and resume. The roof seals both stacks.

If a pair is reversed, that side pushes away and Infie will not hang level.

## Lift and safety margin

The visible air gap between Infie’s crest tops and the arch underside is **9 mm**, inside the 8–10 mm magic-gap range.

Each 6 × 3 mm N52 disc is commonly rated around **1.1 kg** of pull against thick steel at contact. Magnet-to-magnet pull across the assembled gap is much smaller, and it falls quickly as the gap grows. Stacking two discs in each arch pocket raises that pull by roughly **60–70%** over a single disc, without adding weight to Infie.

Design margin:

- Hanging mass: about 12–16 g
- Lift: two crest magnets, each pulling toward a stacked arch pair
- Backup: the 0.20 mm tether keeps Infie upright and centered if she is bumped

Bench-check the assembled stand before tensioning the tether. Infie should rise to the 9 mm gap and stay there. If she does not lift, close the gap toward 8 mm. Do not open it past 10 mm.

## Tether, NFC, and assembly

1. Seat the arch feet in the base mortises and glue them if the fit is loose.
2. Tie the monofilament at Infie’s tail recess and drop the free end through the base’s 1.2 mm bore.
3. Let the magnets lift Infie, then tension the line from the underside cleat until the crest-to-arch gap is 9 mm.
4. Program the NTAG215 sticker, press it into the underside 26.5 mm well, and snap on `infie-mag-nfc-cap.stl`.

`python3 scripts/verify_meshes.py` checks that both magnetic parts stay watertight, keep two enclosed cavities, and hold at least 1.2 mm of wall around each cavity.
