"""Generate the v3 magnetic + NFC + invisible-tether Infie stand."""

from __future__ import annotations

import numpy as np
import manifold3d as m3d
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from generate import figure_scale
from meshlib import (
    as_multipolygon,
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

MAG_DEFAULTS = {
    "base_width": 100.0,
    "base_depth": 56.0,
    "base_height": 14.0,
    "figure_height": 58.0,
    "magnet_diameter": 6.3,
    "magnet_depth": 3.4,
    "nfc_diameter": 26.5,
    "nfc_wall": 1.2,
    "tether_diameter": 1.2,
    "arch_thickness": 9.2,
    "slot_width": 6.3,
    "slot_thickness": 3.3,
    "slot_height": 6.4,
    "loop_radius": 4.75,
    "apex_above_deck": 110.0,
}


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


def teardrop_hole_y(diameter, length):
    """Horizontal hole along +Y with a 45-degree roof for support-free FDM."""
    r = diameter * 0.5
    hole = m3d.Manifold.cylinder(length, r, r, 36).rotate([-90, 0, 0])
    roof = m3d.Manifold.cube((r * 1.15, length, r * 1.15), center=True)
    return hole, roof


def magnet_slot(args):
    """Edge-on 6x3 mm disc slot. Axis: X=diameter, Y=thickness, Z=drop-in height."""
    return m3d.Manifold.cube(
        (args.magnet_diameter, 3.3, 6.4),
        center=True,
    )


def loop_crests(centers):
    left = centers[centers[:, 0] < 0]
    right = centers[centers[:, 0] > 0]
    return left[int(np.argmax(left[:, 1]))], right[int(np.argmax(right[:, 1]))]


def build_mag_figure(geom, args, half=None):
    scale = figure_scale(geom, args.mag_figure_height)
    centers = np.array(geom["core"]["centerline"]) * scale
    # Keep Infie's original tube through most of the loop; crest housings are added later.
    tube_r = float(np.mean(np.array(geom["core"]["radii"]) * scale))
    loop = tube_along_path(centers, tube_r, radial=22, closed=True)
    parts = [trimesh_to_manifold(loop)]

    for eye in geom["eyes"].values():
        c = np.array(eye["center"]) * scale
        r = np.maximum(np.array(eye["radii"]) * scale, [1.45, 1.95, 1.25])
        parts.append(sphere_at(c, r, quality=20))
        nearest = centers[np.argmin(np.linalg.norm(centers - c, axis=1))]
        bridge = tube_along_path(np.vstack([c, nearest]), radius=1.15, radial=12, closed=False)
        parts.append(trimesh_to_manifold(bridge))

    spine = np.array(geom["tail"]["spine"]) * scale
    if len(spine) >= 2:
        spine = spine.copy()
        spine[0] = 0.25 * spine[0] + 0.75 * (centers[0] + centers[len(centers) // 2]) * 0.5
    parts.append(
        trimesh_to_manifold(
            tube_along_path(spine, radius=3.6, radial=16, closed=False, radius_end=1.45)
        )
    )
    for sample in geom["tail"].get("wisp_samples", [])[:5]:
        wisp = np.array(sample) * scale
        if len(wisp) < 3:
            continue
        wisp[0] = spine[0]
        parts.append(
            trimesh_to_manifold(
                tube_along_path(wisp, radius=1.45, radial=10, closed=False, radius_end=0.65)
            )
        )

    body = union_all(parts)
    tm = manifold_to_trimesh(body)
    # Keep a flat back for printing, but leave enough depth for a sealed magnet slot.
    flatten_z = float(tm.bounds[0][2]) + 0.35
    body = body - m3d.Manifold.cube((400, 400, 40), center=True).translate(
        [0, 0, flatten_z - 20]
    )

    # Hidden crest slots. Magnets stand edge-on in print pose so their flat faces
    # point up/down after Infie is stood upright. Both slots share one Z so a
    # single pause-at-height can seal them together.
    left, right = loop_crests(centers)
    slot_z = 0.5 * (float(left[2]) + float(right[2]))
    slot = magnet_slot(args)
    for crest in (left, right):
        # Gentle local thickening keeps >=1.2 mm walls around the shared-Z slot.
        body = body + m3d.Manifold.sphere(5.5, 28).translate(
            [float(crest[0]), float(crest[1]) - 0.6, slot_z]
        )
        body = body - slot.translate([float(crest[0]), float(crest[1]) - 0.4, slot_z])

    # Tail tether bore and knot recess at the lowest tail point.
    tm = manifold_to_trimesh(body)
    tail_tip = spine[-1]
    tip_y = float(tm.bounds[0][1])
    bore_r = args.tether_diameter * 0.5
    bore = m3d.Manifold.cylinder(10.0, bore_r, bore_r, 20).rotate([-90, 0, 0])
    body = body - bore.translate([float(tail_tip[0]), tip_y - 0.4, float(tail_tip[2])])
    knot = m3d.Manifold.cylinder(2.2, 2.1, 2.1, 24).rotate([-90, 0, 0])
    body = body - knot.translate([float(tail_tip[0]), tip_y - 0.2, float(tail_tip[2])])

    if half in ("front", "back"):
        tm = manifold_to_trimesh(body)
        zmid = float(tm.bounds.mean(axis=0)[2])
        if half == "front":
            body = body.trim_by_plane([0, 0, 1], zmid)
            pin = m3d.Manifold.cylinder(2.8, 1.2, 1.2, 20)
            body = body + pin.translate([float(cog[0]), float(cog[1]) + 1.5, zmid - 0.3])
        else:
            body = body.trim_by_plane([0, 0, -1], -zmid)
        tm = manifold_to_trimesh(body)
        tris = [Polygon(face[:, :2]) for face in tm.triangles if Polygon(face[:, :2]).area > 1e-6]
        plate = extrude_poly(as_multipolygon(unary_union(tris)).buffer(0.8), 1.35)
        plate = plate.translate([0, 0, zmid if half == "front" else zmid - 1.35])
        body = union_all([body, plate])

    return translate_to_bed(body)


def arch_centerline(width, height):
    radius = width * 0.5
    left = -radius
    right = radius
    pts = [(left, 0.0), (left, height - radius)]
    for a in np.linspace(np.pi, 0.0, 48):
        pts.append((radius * np.cos(a), height - radius + radius * np.sin(a)))
    pts.extend([(right, height - radius), (right, 0.0)])
    return pts


def build_mag_arch(args, crest_xs=(-22.46, 23.10)):
    width = 86.0
    # Print height includes the tenons; assembled apex sits near apex_above_deck.
    height = args.apex_above_deck + 2.0
    # Wider smooth band hides the 6 mm magnets with no hanging boss.
    band = LineString(arch_centerline(width, height)).buffer(5.0, cap_style=2, join_style=1, resolution=12)
    solid = extrude_poly(band, args.arch_thickness)

    # Place hidden slots on the crown directly above Infie's loop crests.
    radius = width * 0.5
    crown_cy = height - radius
    slot = magnet_slot(args)
    for x in crest_xs:
        x = float(np.clip(x, -radius + 8.0, radius - 8.0))
        y = crown_cy + np.sqrt(max(radius * radius - x * x, 0.0))
        # Shift slightly outward so the inner shell stays >= 1.2 mm.
        outward = np.array([x, y - crown_cy], dtype=np.float64)
        outward /= np.linalg.norm(outward) + 1e-9
        solid = solid - slot.translate(
            [x + outward[0] * 0.4, y + outward[1] * 0.4, args.arch_thickness * 0.5]
        )

    tenon = m3d.Manifold.cube((6.4, 8.0, args.arch_thickness - 1.2), center=True)
    solid = solid + tenon.translate([-width * 0.5, -3.6, args.arch_thickness * 0.5])
    solid = solid + tenon.translate([width * 0.5, -3.6, args.arch_thickness * 0.5])
    return translate_to_bed(solid)


def build_mag_base(args):
    w, d, h = args.mag_base_width, args.mag_base_depth, args.mag_base_height
    slab = extrude_poly(rounded_rect(w, d, 6.0), h)

    # Twin mortises for the arch feet, toward the back of the deck.
    mortise = m3d.Manifold.cube((7.0, 8.6, 8.4), center=True)
    slab = slab - mortise.translate([w * 0.5 - 43.0, d - 10.0, h - 4.0])
    slab = slab - mortise.translate([w * 0.5 + 43.0, d - 10.0, h - 4.0])

    # Center tether bore through the deck, aligned under the apex magnet.
    bore = m3d.Manifold.cylinder(h + 0.6, args.tether_diameter * 0.5, args.tether_diameter * 0.5, 20)
    slab = slab - bore.translate([w * 0.5, d * 0.50, -0.3])

    # Underside NFC well behind a 1.2 mm top wall, plus a flush cover seat.
    nfc_r = args.nfc_diameter * 0.5
    well_depth = h - args.nfc_wall
    well = m3d.Manifold.cylinder(well_depth + 0.2, nfc_r, nfc_r, 64)
    slab = slab - well.translate([w * 0.5, d * 0.50, -0.1])

    # Underside tension-cleat channel leading from the tether bore to a knot well.
    cleat = m3d.Manifold.cube((3.2, 16.0, 2.4), center=True)
    slab = slab - cleat.translate([w * 0.5, d * 0.50 - 10.0, 1.2])
    knot = m3d.Manifold.cylinder(2.6, 3.2, 3.2, 28)
    slab = slab - knot.translate([w * 0.5, d * 0.50 - 18.0, -0.1])

    text = text_at("iSquared.dev", 6.0, w * 0.5, 11.5, min_stroke=0.8)
    letters = extrude_poly(text, 0.8).translate([0, 0, h])
    mark = extrude_poly(place_geom(i_squared_mark(7.0, 0.8), w * 0.5, 44.0), 0.8).translate([0, 0, h])
    return translate_to_bed(union_all([slab, letters, mark]))


def build_nfc_cap(args):
    cap = m3d.Manifold.cylinder(1.8, 13.05, 13.05, 64)
    # Shallow finger notch so the cap can be lifted later.
    notch = m3d.Manifold.cube((6.0, 2.2, 0.8), center=True).translate([0, 12.2, 0.4])
    return translate_to_bed(cap - notch)


def build_magnet_gauge(args):
    dias = [6.1, 6.2, 6.3, 6.4]
    width, depth, height = 52.0, 16.0, 4.4
    plate = extrude_poly(rounded_rect(width, depth, 2.0), height)
    xs = np.linspace(8.0, width - 8.0, len(dias))
    for x, dia in zip(xs, dias):
        pocket = magnet_pocket(dia, 3.4, axis="z")
        plate = plate - pocket.translate([float(x), 9.4, height - 3.4])
        label = text_at(f"{dia:.1f}", 2.4, float(x), 3.4, min_stroke=0.45)
        plate = union_all([plate, extrude_poly(label, 0.6).translate([0, 0, height])])
    return translate_to_bed(plate)


def _crest_xs(geom, args):
    scale = figure_scale(geom, args.mag_figure_height)
    centers = np.array(geom["core"]["centerline"]) * scale
    left, right = loop_crests(centers)
    return float(left[0]), float(right[0])


def magnetic_jobs(geom, args):
    return [
        ("magnetic/infie-mag-base.stl", lambda: build_mag_base(args)),
        ("magnetic/infie-mag-arch.stl", lambda: build_mag_arch(args, crest_xs=_crest_xs(geom, args))),
        ("magnetic/infie-mag-figure.stl", lambda: build_mag_figure(geom, args)),
        ("magnetic/infie-mag-nfc-cap.stl", lambda: build_nfc_cap(args)),
        ("magnetic/magnet-fit-test-gauge.stl", lambda: build_magnet_gauge(args)),
    ]
