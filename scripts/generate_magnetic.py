"""Generate the v3 magnetic + NFC + invisible-tether Infie stand."""

from __future__ import annotations

import numpy as np
import manifold3d as m3d
from shapely.geometry import LineString

from meshlib import (
    extrude_poly,
    i_squared_mark,
    manifold_to_trimesh,
    place_geom,
    rounded_rect,
    sphere_at,
    text_at,
    translate_to_bed,
    trimesh_to_manifold,
    tube_along_path,
    union_all,
    variable_tube,
)

# Magnetic figure is scaled from the loop width. Crests swell to hide the
# magnets; the crossover tapers so the over-under stays open.
MAG_FIGURE_WIDTH = 83.0
MAG_TUBE_DIAMETER = 10.4
CROSS_DIAMETER = 5.6
CROSS_SEPARATION = 9.2
TUBE_RADIAL = 64
TENDRIL_RADIAL = 40
EYE_QUALITY = 56
MAG_WALL = 1.35
SLOT_CLEARANCE = 6.25
FIGURE_SLOT_THICKNESS = 3.30
ARCH_SLOT_THICKNESS = 6.40
SLOT_DROP = 6.40
AIR_GAP = 9.0
SILVER_CLEARANCE = 0.12


def magnet_pocket(diameter, depth, axis="z"):
    """Cylinder pocket with a short entry chamfer."""
    r = diameter * 0.5
    body = m3d.Manifold.cylinder(depth, r, r, 48)
    chamfer = m3d.Manifold.cylinder(0.6, r + 0.45, r, 48)
    pocket = body + chamfer.translate([0, 0, depth - 0.6])
    if axis == "z":
        return pocket
    if axis == "y":
        return pocket.rotate([-90, 0, 0])
    if axis == "-y":
        return pocket.rotate([90, 0, 0])
    if axis == "-z":
        return pocket.rotate([180, 0, 0])
    raise ValueError(axis)


def magnet_slot(diameter, thickness, drop):
    """Edge-on disc slot. X=diameter, Y=thickness, Z=drop-in height.

    The disc stands in the slot during the print-flat pause. After the part is
    stood upright, the thickness axis is vertical, so the flat pole faces point
    up on Infie and down on the arch.
    """
    return m3d.Manifold.cube((diameter, thickness, drop), center=True)


def magnetic_scale(geom, target_width):
    centers = np.array(geom["core"]["centerline"])
    src_w = float(centers[:, 0].max() - centers[:, 0].min())
    return target_width / src_w


def resample_closed(points, count):
    pts = np.asarray(points, dtype=np.float64)
    if np.linalg.norm(pts[0] - pts[-1]) > 1e-8:
        pts = np.vstack([pts, pts[0]])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(seg)])
    sample = np.linspace(0.0, arc[-1], count, endpoint=False)
    out = np.column_stack([np.interp(sample, arc, pts[:, i]) for i in range(3)])
    return out


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def crossing_centers(xy):
    """Return the two centerline passes through the infinity crossover."""
    xy = np.asarray(xy, dtype=np.float64)
    # The crossover sits near x=0, between the two lobe centers.
    near = np.where(np.abs(xy[:, 0]) < 4.0)[0]
    if len(near) < 2:
        near = np.argsort(np.abs(xy[:, 0]))[:24]
    # Split those samples into the two strands by index gaps.
    groups = []
    current = [int(near[0])]
    for idx in near[1:]:
        if int(idx) - current[-1] <= 3:
            current.append(int(idx))
        else:
            groups.append(current)
            current = [int(idx)]
    groups.append(current)
    if len(groups) >= 2 and groups[0][0] == 0 and groups[-1][-1] == len(xy) - 1:
        groups[0] = groups[-1] + groups[0]
        groups.pop()
    groups = sorted(groups, key=len, reverse=True)[:2]
    picks = []
    for group in groups:
        pts = xy[group]
        picks.append(int(group[int(np.argmin(np.abs(pts[:, 0])))]))
    if len(picks) < 2:
        order = np.argsort(np.abs(xy[:, 0]))
        picks = [int(order[0]), int(order[len(order) // 2])]
    return picks[0], picks[1]


def sculpted_loop(geom, scale, crest_diameter):
    """Scale Infie's loop, taper the crossover, and restore the over-under."""
    raw = np.array(geom["core"]["centerline"], dtype=np.float64) * scale
    centers = resample_closed(raw, 448)
    # Keep the companion Z sign so one strand stays in front of the other.
    z_sign = np.sign(centers[:, 2])
    z_sign[z_sign == 0] = 1.0
    xy = centers[:, :2]
    i_a, i_b = crossing_centers(xy)
    cross_a = xy[i_a]
    cross_b = xy[i_b]
    left, right = loop_crests(centers)
    crest_xy = np.vstack([left[:2], right[:2]])

    radii = []
    zs = []
    for i, point in enumerate(xy):
        d_cross = min(np.linalg.norm(point - cross_a), np.linalg.norm(point - cross_b))
        d_crest = min(np.linalg.norm(point - crest_xy[0]), np.linalg.norm(point - crest_xy[1]))
        # 0 at the crossover, 1 toward the crests and outer lobes.
        swell = smoothstep(5.0, 26.0, d_cross)
        radius = 0.5 * CROSS_DIAMETER + swell * (0.5 * crest_diameter - 0.5 * CROSS_DIAMETER)
        # Hold the full over-under through the crossing, then ease back to the crests.
        over = 1.0 - smoothstep(7.0, 24.0, d_cross)
        z = float(z_sign[i]) * 0.5 * CROSS_SEPARATION * over
        # Crests share one print plane so both magnet slots seal together.
        crest_pull = 1.0 - smoothstep(7.0, 18.0, d_crest)
        z *= 1.0 - crest_pull
        radii.append(radius)
        zs.append(z)
    centers[:, 2] = np.asarray(zs)
    return centers, np.asarray(radii), (i_a, i_b)


def loop_crests(centers):
    left = centers[centers[:, 0] < 0]
    right = centers[centers[:, 0] > 0]
    return left[int(np.argmax(left[:, 1]))], right[int(np.argmax(right[:, 1]))]


def eye_layout(geom, scale, centers):
    eyes = []
    for name in ("Eye_L", "Eye_R"):
        eye = geom["eyes"][name]
        c = np.array(eye["center"], dtype=np.float64) * scale
        nearest = centers[np.argmin(np.linalg.norm(centers[:, :2] - c[:2], axis=1))]
        c[2] = float(nearest[2]) + 1.35
        r = np.maximum(np.array(eye["radii"]) * scale, [2.15, 2.95, 1.95])
        eyes.append((c, r, nearest))
    return eyes


def braid_paths(root, tip):
    """Five organic tendrils that splay, weave, and rejoin at the tip."""
    # Lateral splay, depth weave, wave count, phase, and root bias.
    specs = (
        (3.8, 0.62, 1.05, 0.15, -1.85),
        (2.3, 0.78, 1.28, 1.45, -0.70),
        (1.5, 0.48, 0.82, 2.70, 0.05),
        (2.5, 0.74, 1.22, 3.95, 0.78),
        (4.0, 0.58, 0.98, 5.20, 1.95),
    )
    paths = []
    ts = np.linspace(0.0, 1.0, 128)
    spine = tip - root
    for amp, z_amp, waves, phase, bias in specs:
        pts = []
        for t in ts:
            # Roots stay fused, then the bundle opens like tree-support branches.
            open_up = smoothstep(0.02, 0.22, t)
            gather = 1.0 - smoothstep(0.72, 1.0, t)
            envelope = open_up * gather
            wave = np.sin(phase + t * waves * 2.0 * np.pi)
            drift = bias * envelope * (1.0 - 0.35 * t)
            x = root[0] + t * spine[0] + drift + amp * envelope * wave
            y = root[1] + t * spine[1]
            z = root[2] + t * spine[2] + z_amp * envelope * np.cos(phase + t * waves * 2.0 * np.pi)
            pts.append([x, y, z])
        paths.append(np.asarray(pts, dtype=np.float64))
    return paths


def braid_grafts(paths):
    """Short fused bridges so the bundle reads as branching roots, not loose stubs."""
    grafts = []
    pairs = ((0, 1, 0.34, 0.46), (3, 4, 0.38, 0.52), (1, 2, 0.58, 0.70))
    for a, b, ta, tb in pairs:
        ia = int(round(ta * (len(paths[a]) - 1)))
        ib = int(round(tb * (len(paths[b]) - 1)))
        start = paths[a][ia]
        end = paths[b][ib]
        mid = 0.5 * (start + end)
        mid[2] += 0.35
        grafts.append(resample_open(np.vstack([start, mid, end]), 28))
    return grafts


def figure_solids(geom, args):
    scale = magnetic_scale(geom, args.mag_figure_width)
    centers, radii, cross_idx = sculpted_loop(geom, scale, args.mag_tube_diameter)
    loop = variable_tube(centers, radii, radial=TUBE_RADIAL, closed=True)
    parts = [trimesh_to_manifold(loop)]
    eyes = eye_layout(geom, scale, centers)

    for c, r, nearest in eyes:
        parts.append(sphere_at(c, r, quality=EYE_QUALITY))
        stalk = np.vstack([nearest, 0.55 * nearest + 0.45 * c, c])
        stalk = resample_open(stalk, 28)
        stalk_r = np.linspace(1.32, 1.16, len(stalk))
        parts.append(trimesh_to_manifold(variable_tube(stalk, stalk_r, radial=TENDRIL_RADIAL, closed=False)))

    cross = 0.5 * (centers[cross_idx[0]] + centers[cross_idx[1]])
    root = cross.copy()
    root[1] -= 1.4
    # Start the bundle inside the crossover so the swollen roots fuse to both strands.
    root[2] = 0.0
    tip = np.array([0.4, float(centers[:, 1].min()) - 28.0, 0.0])
    # Pull the tip from the scaled tail so the plume keeps Infie's length.
    spine = np.array(geom["tail"]["spine"], dtype=np.float64) * scale
    tip[0] = float(spine[-1, 0]) * 0.35
    tip[1] = float(spine[-1, 1])
    paths = braid_paths(root, tip)
    for path in paths:
        t = np.linspace(0.0, 1.0, len(path))
        # Swollen roots bridge the over-under gap, then taper into the printable tendril.
        root_swell = 1.0 - smoothstep(0.0, 0.18, t)
        tendril_r = np.linspace(1.32, 1.08, len(path)) + 0.96 * root_swell
        parts.append(trimesh_to_manifold(variable_tube(path, tendril_r, radial=TENDRIL_RADIAL, closed=False)))
    for graft in braid_grafts(paths):
        graft_r = np.full(len(graft), 1.12)
        parts.append(trimesh_to_manifold(variable_tube(graft, graft_r, radial=TENDRIL_RADIAL, closed=False)))
    # Unified braided tip, wide enough for the hidden tether pinhole.
    tip_path = np.vstack([tip + [0.0, 2.2, 0.0], tip, tip + [0.0, -2.0, 0.0]])
    parts.append(
        trimesh_to_manifold(variable_tube(tip_path, [1.55, 1.48, 1.28], radial=TENDRIL_RADIAL, closed=False))
    )
    return union_all(parts), centers, radii, eyes, tip


def resample_open(points, count):
    pts = np.asarray(points, dtype=np.float64)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(seg)])
    if arc[-1] < 1e-6:
        return np.repeat(pts[:1], count, axis=0)
    sample = np.linspace(0.0, arc[-1], count)
    return np.column_stack([np.interp(sample, arc, pts[:, i]) for i in range(3)])


def flatten_ribbon(path, radii, radial=40):
    rod = variable_tube(path, radii, radial=radial, closed=False)
    pivot = rod.bounds.mean(axis=0)
    rod.apply_translation(-pivot)
    rod.apply_scale([1.0, 1.0, 0.58])
    rod.apply_translation(pivot)
    return trimesh_to_manifold(rod)


def silver_layout(eyes, centers, radii, cross_idx):
    """Accent pieces and the open seats that receive them with ~0.2 mm clearance."""
    accents = []
    seats = []
    for c, r, _nearest in eyes:
        cap_c = c.copy()
        cap_c[2] += r[2] * 0.58
        cap_r = np.array([r[0] * 0.60, r[1] * 0.58, 0.68])
        accents.append(sphere_at(cap_c, cap_r, quality=48))
        seat_c = cap_c.copy()
        seat_c[2] += 0.34
        seats.append(sphere_at(seat_c, cap_r + np.array([SILVER_CLEARANCE, SILVER_CLEARANCE, 0.28]), quality=40))
    # Ribbon follows the front crossing strand and sits in a shallow groove.
    front = cross_idx[0] if centers[cross_idx[0], 2] >= centers[cross_idx[1], 2] else cross_idx[1]
    idx = [(front + d) % len(centers) for d in range(-18, 19)]
    ribbon = centers[idx].copy()
    ribbon[:, 2] = centers[idx, 2] + radii[idx] - 0.40
    ribbon_r = np.full(len(ribbon), 0.72)
    accents.append(flatten_ribbon(ribbon, ribbon_r, radial=40))
    seat_path = ribbon.copy()
    seat_path[:, 2] += 0.26
    seats.append(flatten_ribbon(seat_path, ribbon_r + SILVER_CLEARANCE, radial=36))
    return accents, seats


def silver_pieces(eyes, centers, radii, cross_idx):
    accents, _seats = silver_layout(eyes, centers, radii, cross_idx)
    return accents


def magnetic_figure_model(geom, args, half=None):
    if half is not None:
        raise ValueError("magnetic figure is a one-piece print")
    body, centers, radii, eyes, tip = figure_solids(geom, args)
    # Open recesses for the silver caps and ribbon. The cutters break the front
    # face so the seats stay open instead of becoming enclosed voids.
    _accents, seats = silver_layout(eyes, centers, radii, crossing_centers(centers[:, :2]))
    for seat in seats:
        body = body - seat

    left, right = loop_crests(centers)
    slot = magnet_slot(args.magnet_diameter, FIGURE_SLOT_THICKNESS, SLOT_DROP)
    tm = manifold_to_trimesh(body)
    zmin = float(tm.bounds[0][2])
    # Crests share one plane. Snap the cavity roof to a 0.2 mm layer.
    crest_z = 0.5 * (float(left[2]) + float(right[2]))
    cavity_top = np.floor((crest_z - zmin + SLOT_DROP * 0.5) / 0.2) * 0.2
    slot_z = zmin + cavity_top - SLOT_DROP * 0.5
    for crest in (left, right):
        body = body - slot.translate([float(crest[0]), float(crest[1]), slot_z])

    tm = manifold_to_trimesh(body)
    tip_y = float(tm.bounds[0][1])
    # Tiny hidden pinhole for 0.20 mm monofilament, kept inside the braided tip.
    bore_r = 0.40
    bore = m3d.Manifold.cylinder(10.0, bore_r, bore_r, 24).rotate([-90, 0, 0])
    body = body - bore.translate([float(tip[0]), tip_y - 0.3, float(tip[2])])
    return body


def build_mag_figure(geom, args, half=None):
    return translate_to_bed(magnetic_figure_model(geom, args, half))


def silver_accent_model(geom, args):
    """Silver pieces in the same model space as the magnetic figure."""
    scale = magnetic_scale(geom, args.mag_figure_width)
    centers, radii, cross_idx = sculpted_loop(geom, scale, args.mag_tube_diameter)
    eyes = eye_layout(geom, scale, centers)
    return silver_pieces(eyes, centers, radii, cross_idx)


def build_silver_accent(geom, args):
    scale = magnetic_scale(geom, args.mag_figure_width)
    centers, radii, cross_idx = sculpted_loop(geom, scale, args.mag_tube_diameter)
    eyes = eye_layout(geom, scale, centers)
    pieces = silver_pieces(eyes, centers, radii, cross_idx)
    # Print the accent as separate islands on one plate, already oriented flat.
    laid = []
    cursor = 0.0
    for piece in pieces:
        tm = manifold_to_trimesh(piece)
        piece = piece.translate([-float(tm.bounds[0][0]) + cursor, -float(tm.bounds[0][1]), -float(tm.bounds[0][2])])
        laid.append(piece)
        cursor += float(tm.bounds[1][0] - tm.bounds[0][0]) + 4.0
    return union_all(laid)


def arch_centerline(width, height):
    radius = width * 0.5
    left = -radius
    right = radius
    pts = [(left, 0.0), (left, height - radius)]
    for a in np.linspace(np.pi, 0.0, 56):
        pts.append((radius * np.cos(a), height - radius + radius * np.sin(a)))
    pts.extend([(right, height - radius), (right, 0.0)])
    return pts


def arch_layout(args, crest_xs):
    """Return arch centerline width and print height for the scaled figure."""
    span = abs(float(crest_xs[1]) - float(crest_xs[0]))
    # Inner opening clears the scaled loop, with the band outside that opening.
    inner = max(args.mag_figure_width + 16.0, span + 28.0)
    band = args.arch_band
    width = inner + band
    # Print height is chosen later from the assembled gap; this is the portal rise.
    height = args.apex_above_deck
    return width, height, band


def build_mag_arch(args, crest_xs=(-31.3, 32.2)):
    width, height, band = arch_layout(args, crest_xs)
    band_poly = LineString(arch_centerline(width, height)).buffer(
        band * 0.5, cap_style=2, join_style=1, resolution=14
    )
    solid = extrude_poly(band_poly, args.arch_thickness)

    radius = width * 0.5
    crown_cy = height - radius
    slot = magnet_slot(args.magnet_diameter, ARCH_SLOT_THICKNESS, SLOT_DROP)
    # Center the stack in Z, then snap the open top onto a 0.2 mm layer.
    cavity_top = np.floor((args.arch_thickness - MAG_WALL) / 0.2) * 0.2
    slot_z = cavity_top - SLOT_DROP * 0.5
    for x in crest_xs:
        x = float(np.clip(x, -radius + band, radius - band))
        y = crown_cy + np.sqrt(max(radius * radius - x * x, 0.0))
        outward = np.array([x, y - crown_cy], dtype=np.float64)
        outward /= np.linalg.norm(outward) + 1e-9
        # Keep the axis-aligned stack on the crown centerline. The crown is
        # sloped above Infie's crests, so a band-centered slot stays enclosed.
        solid = solid - slot.translate([x, y, slot_z])

    tenon = m3d.Manifold.cube((7.2, 8.4, args.arch_thickness - 1.4), center=True)
    solid = solid + tenon.translate([-width * 0.5, -3.8, args.arch_thickness * 0.5])
    solid = solid + tenon.translate([width * 0.5, -3.8, args.arch_thickness * 0.5])
    return translate_to_bed(solid)


def build_mag_base(args):
    w, d, h = args.mag_base_width, args.mag_base_depth, args.mag_base_height
    slab = extrude_poly(rounded_rect(w, d, 7.0), h)

    foot_x = args.mag_arch_foot_x
    mortise = m3d.Manifold.cube((7.8, 9.0, 8.6), center=True)
    slab = slab - mortise.translate([w * 0.5 - foot_x, d - 11.0, h - 4.1])
    slab = slab - mortise.translate([w * 0.5 + foot_x, d - 11.0, h - 4.1])

    bore = m3d.Manifold.cylinder(h + 0.6, args.tether_diameter * 0.5, args.tether_diameter * 0.5, 20)
    slab = slab - bore.translate([w * 0.5, d * 0.50, -0.3])

    nfc_r = args.nfc_diameter * 0.5
    well_depth = h - args.nfc_wall
    well = m3d.Manifold.cylinder(well_depth + 0.2, nfc_r, nfc_r, 64)
    slab = slab - well.translate([w * 0.5, d * 0.50, -0.1])

    cleat = m3d.Manifold.cube((3.2, 18.0, 2.4), center=True)
    slab = slab - cleat.translate([w * 0.5, d * 0.50 - 11.0, 1.2])
    knot = m3d.Manifold.cylinder(2.6, 3.2, 3.2, 28)
    slab = slab - knot.translate([w * 0.5, d * 0.50 - 20.0, -0.1])

    text = text_at("iSquared.dev", 6.4, w * 0.5, 12.0, min_stroke=0.8)
    letters = extrude_poly(text, 0.8).translate([0, 0, h])
    mark = extrude_poly(place_geom(i_squared_mark(7.4, 0.8), w * 0.5, d - 12.0), 0.8).translate(
        [0, 0, h]
    )
    return translate_to_bed(union_all([slab, letters, mark]))


def build_nfc_cap(args):
    cap = m3d.Manifold.cylinder(1.8, 13.05, 13.05, 64)
    notch = m3d.Manifold.cube((6.0, 2.2, 0.8), center=True).translate([0, 12.2, 0.4])
    return translate_to_bed(cap - notch)


def build_magnet_gauge(args):
    dias = [6.15, 6.25, 6.35, 6.45]
    width, depth, height = 56.0, 16.0, 4.4
    plate = extrude_poly(rounded_rect(width, depth, 2.0), height)
    xs = np.linspace(8.5, width - 8.5, len(dias))
    for x, dia in zip(xs, dias):
        pocket = magnet_pocket(dia, 3.4, axis="z")
        plate = plate - pocket.translate([float(x), 9.4, height - 3.4])
        label = text_at(f"{dia:.2f}", 2.3, float(x), 3.3, min_stroke=0.45)
        plate = union_all([plate, extrude_poly(label, 0.6).translate([0, 0, height])])
    return translate_to_bed(plate)


def crest_xs(geom, args):
    scale = magnetic_scale(geom, args.mag_figure_width)
    centers, _radii, _cross = sculpted_loop(geom, scale, args.mag_tube_diameter)
    left, right = loop_crests(centers)
    return float(left[0]), float(right[0])


def magnetic_jobs(geom, args):
    xs = crest_xs(geom, args)
    width, _, _ = arch_layout(args, xs)
    args.mag_arch_foot_x = width * 0.5
    return [
        ("magnetic/infie-mag-base.stl", lambda: build_mag_base(args)),
        ("magnetic/infie-mag-arch.stl", lambda: build_mag_arch(args, crest_xs=xs)),
        ("magnetic/infie-mag-figure.stl", lambda: build_mag_figure(geom, args)),
        ("magnetic/infie-mag-silver-accent.stl", lambda: build_silver_accent(geom, args)),
        ("magnetic/infie-mag-nfc-cap.stl", lambda: build_nfc_cap(args)),
        ("magnetic/magnet-fit-test-gauge.stl", lambda: build_magnet_gauge(args)),
    ]
