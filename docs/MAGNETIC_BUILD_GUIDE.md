# Magnetic Infie stand build guide

This is the v3 fundraising stand: a smooth arch, a sculpted Infie with hidden magnets, an invisible tether, and an NFC base. The magnets stay fully enclosed. Nothing on the outside should show where they sit.

Print on a stock Ender 3: 0.4 mm nozzle, 0.2 mm layers, PLA.

## Hardware

| Part | Spec | Qty |
| --- | --- | --- |
| Disc magnets | 6 mm diameter × 3 mm thick, N48 or N52, same SKU | 6 |
| NFC sticker | 25 mm NTAG215, program to `https://isquared.dev/prototype/` | 1 |
| Tether | 0.20 mm clear monofilament | 1 length |
| Glue | CA, tiny dab per magnet and for the silver accent | as needed |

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
| `stl/magnetic/infie-mag-figure.stl` | 93.4 × 81.8 × 14.9 mm, print on its back |
| `stl/magnetic/infie-mag-silver-accent.stl` | 29.1 × 12.3 × 1.4 mm, three flat islands |
| `stl/magnetic/infie-mag-arch.stl` | 125.4 × 142.6 × 9.6 mm, print on its side |
| `stl/magnetic/infie-mag-base.stl` | 148.0 × 68.0 × 14.8 mm |
| `stl/magnetic/infie-mag-nfc-cap.stl` | 26.1 × 26.1 × 1.8 mm |
| `stl/magnetic/magnet-fit-test-gauge.stl` | 56.0 × 16.0 × 5.0 mm |

Infie’s loop is a smooth variable-radius tube. It swells to **10.4 mm** at the upper-left and upper-right crests so each 6 × 3 mm cavity stays buried, and it tapers to **5.6 mm** through the center crossover. The two crossing strands keep a true over-under offset: one strand passes in front of the other, with about **3.6 mm** of air between the tube surfaces. Crest cavities stay inside the swollen tube. Measured wall around each cavity is at least **1.34 mm** on the figure and **1.40 mm** on the arch. There are no crest knobs, cups, or arch bosses.

The tail is a braided bundle of five tendrils, each at least **2.16 mm** in diameter, gathering into one tip. The tip carries a hidden **0.8 mm** pinhole for the 0.20 mm monofilament.

## Figure print orientation

Print `infie-mag-figure.stl` **on its back**:

- The flat back of the loop sits on the bed. In the STL, that back face is **Z = 0**.
- The loop lies in XY. The tail points toward **Y = 0**, and the two crests point toward high Y.
- Print Z is the thickness of the figure. The front crossing strand is the upper strand.

This orientation keeps the infinity silhouette flat and puts the magnet slots opening upward for the pause.

The over-under crossing leaves a gentle bridge: the front strand passes above the rear strand. The braided tail also sits above the back plane. Use supports for those two regions only:

- Support type: tree supports, or normal supports touching the build plate
- Support Z distance: 0.2 mm
- Support density: low, just enough to hold the crossover bridge and the hanging tendrils
- Do not support the open magnet slots

After the print, clip the supports from the underside of the crossing and from the tail. The front face, eyes, and silver seats should come off the printer clean.

## Figure slicer settings

Keep Infie light so the magnets can lift her:

- 0.4 mm nozzle
- 0.2 mm layers
- 2 perimeters
- 10–15% gyroid infill
- 3 top and bottom layers
- tree supports as described above

Solid volume is about 16.3 cm³, roughly 20 g if printed solid. At 2 perimeters and 12–15% gyroid the printed figure should land near **11–14 g**, plus about **1.3 g** for the two magnets. Target hanging mass is about **12–16 g**.

## Silver accent

`stl/magnetic/infie-mag-silver-accent.stl` holds two eye caps and one energy ribbon. The figure has matching recesses with about **0.2 mm** clearance.

Two single-color-friendly finishes:

1. **Teal PLA body + separate Silver Silk PLA accent.** Print the figure in teal. Print the accent plate in Silver Silk PLA. A few minutes is enough: 0.2 mm layers, 3 perimeters, 100% infill, no supports. Press each piece into its recess and lock it with a tiny dab of CA. The caps and ribbon should sit flush, with the silver just proud of the teal.
2. **Whole body in Dual-Color Teal & Silver Silk PLA.** Load the dual-color silk and print `infie-mag-figure.stl` as one body. The sculpt, hidden magnets, and braided tail stay the same. The separate accent plate is optional on this path; the teal-and-silver shimmer comes from the silk itself.

The stand renders show option 1, with the accent in silver so the eye caps and ribbon read clearly against the teal body.

## Pause-at-height

Print the gauge first. Default slot clearance is **6.25 mm**. The gauge pockets are 6.15 / 6.25 / 6.35 / 6.45 mm.

Layer numbers below assume **0.2 mm** layers, with layer 1 ending at Z = 0.2 mm.

### Figure

1. Pause at **Z = 10.6 mm**, **layer 53**.
2. Both crest slots are fully formed and still open. The slot roofs start on the next layers.
3. Check polarity before the magnets go in. The face that will attract the arch must point toward the crest crown, which becomes upward after Infie is stood up.
4. Drop one magnet into each slot, add a tiny dab of CA, and resume.
5. A stock Ender 3 brass nozzle is non-magnetic, so it will not pull the magnets out.
6. Keep supports enabled through the pause. The nozzle path should stay clear of the open slots.

### Arch

Print `infie-mag-arch.stl` flat on its side. No supports.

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

Bench-check the assembled stand before tensioning the tether. Infie should rise to the 9 mm gap and stay there. If she does not lift, close the gap toward 8 mm. Keep the gap at or under 10 mm.

## Tether, NFC, and assembly

1. Seat the arch feet in the base mortises and glue them if the fit is loose.
2. If you printed the separate silver accent, glue the eye caps and ribbon into their recesses.
3. Tie the monofilament through Infie’s hidden tail pinhole and drop the free end through the base’s 1.2 mm bore.
4. Let the magnets lift Infie, then tension the line from the underside cleat until the crest-to-arch gap is 9 mm.
5. Program the NTAG215 sticker, press it into the underside 26.5 mm well, and snap on `infie-mag-nfc-cap.stl`.

`python3 scripts/verify_meshes.py` checks that every STL is watertight and fits the Ender 3 bed, and that both magnetic parts keep two enclosed cavities with at least 1.2 mm of wall around each cavity.
