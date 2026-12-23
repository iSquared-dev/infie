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
)

# Magnetic figure is scaled from the loop width, then the tube is set to a
# uniform diameter that can hide a 6 mm disc with no external housing.
MAG_FIGURE_WIDTH = 83.0
MAG_TUBE_DIAMETER = 10.2
MAG_WALL = 1.35
SLOT_CLEARANCE = 6.25
FIGURE_SLOT_THICKNESS = 3.30
ARCH_SLOT_THICKNESS = 6.40
SLOT_DROP = 6.40
AIR_GAP = 9.0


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


def planar_loop(geom, scale):
    """Scale the loop and bring its centerline onto one print plane.

    The companion loop twists in Z. At magnetic scale that twist is wider than
    a 9.6 mm tube can hide, so the magnetic figure keeps Infie's XY silhouette
    and uses a shared crest plane. Both cavities then seal on one pause.
    """
    centers = np.array(geom["core"]["centerline"], dtype=np.float64) * scale
    centers[:, 2] = 0.0
    return centers


def loop_crests(centers):
    left = centers[centers[:, 0] < 0]
    right = centers[centers[:, 0] > 0]
    return left[int(np.argmax(left[:, 1]))], right[int(np.argmax(right[:, 1]))]


def build_mag_figure(geom, args, half=None):
    if half is not None:
        raise ValueError("magnetic figure is a one-piece print")
    scale = magnetic_scale(geom, args.mag_figure_width)
    centers = planar_loop(geom, scale)
    tube_r = args.mag_tube_diameter * 0.5
    loop = tube_along_path(centers, tube_r, radial=28, closed=True)
    parts = [trimesh_to_manifold(loop)]

    for eye in geom["eyes"].values():
        c = np.array(eye["center"], dtype=np.float64) * scale
        c[2] = tube_r * 0.18
        r = np.maximum(np.array(eye["radii"]) * scale, [1.7, 2.3, 1.45])
        parts.append(sphere_at(c, r, quality=22))
        nearest = centers[np.argmin(np.linalg.norm(centers[:, :2] - c[:2], axis=1))]
        bridge = tube_along_path(np.vstack([c, nearest]), radius=1.35, radial=12, closed=False)
        parts.append(trimesh_to_manifold(bridge))

    spine = np.array(geom["tail"]["spine"], dtype=np.float64) * scale
    spine[:, 2] *= 0.15
    if len(spine) >= 2:
        spine = spine.copy()
        spine[0] = 0.25 * spine[0] + 0.75 * (centers[0] + centers[len(centers) // 2]) * 0.5
        spine[0, 2] = 0.0
    parts.append(
        trimesh_to_manifold(
            tube_along_path(spine, radius=4.4, radial=16, closed=False, radius_end=1.7)
        )
    )
    for sample in geom["tail"].get("wisp_samples", [])[:5]:
        wisp = np.array(sample, dtype=np.float64) * scale
        if len(wisp) < 3:
            continue
        wisp[:, 2] *= 0.15
        wisp[0] = spine[0]
        parts.append(
            trimesh_to_manifold(
                tube_along_path(wisp, radius=1.7, radial=10, closed=False, radius_end=0.75)
            )
        )

    body = union_all(parts)
    # Seat the round tube on the bed with only a hair of flat, keeping the
    # cavity walls inside the uniform cross-section.
    tm = manifold_to_trimesh(body)
    flatten_z = float(tm.bounds[0][2]) + 0.15
    body = body - m3d.Manifold.cube((500, 500, 40), center=True).translate(
        [0, 0, flatten_z - 20]
    )

    left, right = loop_crests(centers)
    slot = magnet_slot(args.magnet_diameter, FIGURE_SLOT_THICKNESS, SLOT_DROP)
    # Shared Z keeps both roofs on one pause. After the bed shift, place the
    # cavity top on a 0.2 mm layer boundary with >=1.2 mm of roof above it.
    tm = manifold_to_trimesh(body)
    zmin = float(tm.bounds[0][2])
    printed_height = float(tm.bounds[1][2]) - zmin
    # Drop the cavity below the curved crown so the slot corners keep >=1.2 mm.
    cavity_top = np.floor((printed_height - 1.8) / 0.2) * 0.2
    slot_z = zmin + cavity_top - SLOT_DROP * 0.5
    for crest in (left, right):
        # Center the slot on the crest so the round 10 mm tube keeps >=1.2 mm
        # at the cavity corners. The upward pole face then sits behind the crest.
        body = body - slot.translate([float(crest[0]), float(crest[1]), slot_z])

    tm = manifold_to_trimesh(body)
    tail_tip = spine[-1]
    tip_y = float(tm.bounds[0][1])
    bore_r = args.tether_diameter * 0.5
    bore = m3d.Manifold.cylinder(12.0, bore_r, bore_r, 20).rotate([-90, 0, 0])
    body = body - bore.translate([float(tail_tip[0]), tip_y - 0.4, float(tail_tip[2])])
    knot = m3d.Manifold.cylinder(2.4, 2.3, 2.3, 24).rotate([-90, 0, 0])
    body = body - knot.translate([float(tail_tip[0]), tip_y - 0.2, float(tail_tip[2])])
    return translate_to_bed(body)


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
    centers = planar_loop(geom, scale)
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
        ("magnetic/infie-mag-nfc-cap.stl", lambda: build_nfc_cap(args)),
        ("magnetic/magnet-fit-test-gauge.stl", lambda: build_magnet_gauge(args)),
    ]
