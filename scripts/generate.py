#!/usr/bin/env python3
"""Generate Infie GDC cards, the 3 mm-rod stand, and the magnetic NFC stand."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import manifold3d as m3d
import numpy as np
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

from meshlib import (
    FORM_LABEL,
    FORMS,
    ROOT,
    as_multipolygon,
    circle,
    ellipse_poly,
    extrude_poly,
    i_squared_mark,
    load_geometry,
    manifold_to_trimesh,
    place_geom,
    rounded_rect,
    save_stl,
    sphere_at,
    text_at,
    thicken_to_min_stroke,
    translate_to_bed,
    trimesh_to_manifold,
    tube_along_path,
    union_all,
)

CARD_DEFAULTS = {
    "width": 85.0,
    "height": 55.0,
    "corner_radius": 3.0,
    "base_z": 1.4,
    "mid_z": 2.2,
    "top_z": 3.0,
    "min_stroke": 0.8,
}

FLOAT_DEFAULTS = {
    "base_width": 76.0,
    "base_depth": 52.0,
    "base_height": 12.0,
    "figure_height": 58.0,
    "rod_diameter": 3.0,
    "socket_diameter": 3.25,
    "socket_depth": 9.5,
    "float_gap": 42.0,
}


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--all", action="store_true", help="Generate every STL")
    p.add_argument("--cards", action="store_true")
    p.add_argument("--floating", action="store_true")
    p.add_argument("--magnetic", action="store_true")
    p.add_argument("--card-width", type=float, default=CARD_DEFAULTS["width"])
    p.add_argument("--card-height", type=float, default=CARD_DEFAULTS["height"])
    p.add_argument("--corner-radius", type=float, default=CARD_DEFAULTS["corner_radius"])
    p.add_argument("--base-z", type=float, default=CARD_DEFAULTS["base_z"])
    p.add_argument("--mid-z", type=float, default=CARD_DEFAULTS["mid_z"])
    p.add_argument("--top-z", type=float, default=CARD_DEFAULTS["top_z"])
    p.add_argument("--min-stroke", type=float, default=CARD_DEFAULTS["min_stroke"])
    p.add_argument("--rod-diameter", type=float, default=FLOAT_DEFAULTS["rod_diameter"])
    p.add_argument("--socket-diameter", type=float, default=FLOAT_DEFAULTS["socket_diameter"])
    p.add_argument("--socket-depth", type=float, default=FLOAT_DEFAULTS["socket_depth"])
    p.add_argument("--figure-height", type=float, default=FLOAT_DEFAULTS["figure_height"])
    p.add_argument("--base-width", type=float, default=FLOAT_DEFAULTS["base_width"])
    p.add_argument("--mag-base-width", type=float, default=148.0)
    p.add_argument("--mag-base-depth", type=float, default=68.0)
    p.add_argument("--mag-base-height", type=float, default=14.0)
    p.add_argument("--mag-figure-height", type=float, default=58.0)
    p.add_argument("--mag-figure-width", type=float, default=83.0)
    p.add_argument("--mag-tube-diameter", type=float, default=10.2)
    p.add_argument("--magnet-diameter", type=float, default=6.25)
    p.add_argument("--magnet-depth", type=float, default=3.3)
    p.add_argument("--nfc-diameter", type=float, default=26.5)
    p.add_argument("--nfc-wall", type=float, default=1.2)
    p.add_argument("--tether-diameter", type=float, default=1.2)
    p.add_argument("--arch-thickness", type=float, default=9.6)
    p.add_argument("--arch-band", type=float, default=13.2)
    p.add_argument("--apex-above-deck", type=float, default=128.0)
    p.add_argument("--mag-arch-foot-x", type=float, default=58.0)
    p.add_argument("--out", type=Path, default=ROOT / "stl")
    return p.parse_args()


def infie_card_transform(geom, card_w, card_h):
    """Map Infie world XY into the card motif window."""
    centers = np.array(geom["core"]["centerline"])
    tail = np.array(geom["tail"]["spine"])
    pts = np.vstack([centers[:, :2], tail[:, :2]])
    minx, miny = pts.min(axis=0)
    maxx, maxy = pts.max(axis=0)
    src_w = maxx - minx
    src_h = maxy - miny
    # Motif sits in the middle band of the card.
    dst_w, dst_h = 62.0, 30.5
    scale = min(dst_w / src_w, dst_h / src_h)
    cx = (minx + maxx) * 0.5
    cy = (miny + maxy) * 0.5
    ox = card_w * 0.5
    oy = 29.6

    def xf_xy(xy):
        xy = np.asarray(xy, dtype=np.float64)
        out = np.empty_like(xy)
        out[..., 0] = (xy[..., 0] - cx) * scale + ox
        out[..., 1] = (xy[..., 1] - cy) * scale + oy
        return out

    return xf_xy, scale


def loop_ribbon(geom, xf, scale, extra=0.0):
    centers = np.array(geom["core"]["centerline"])
    xy = xf(centers[:, :2])
    radius = (geom["core"]["mean_radius"] + extra) * scale
    line = LineString(np.vstack([xy, xy[0]]))
    return as_multipolygon(line.buffer(radius, resolution=12, cap_style=1, join_style=1))


def tail_shape(geom, xf, scale):
    spine = np.array(geom["tail"]["spine"])
    xy = xf(spine[:, :2])
    # Width tapers toward the tip, matching the mist plume.
    parts = []
    for i in range(len(xy) - 1):
        t = i / max(len(xy) - 2, 1)
        width = (0.42 * (1 - t) + 0.10 * t) * scale
        parts.append(LineString([xy[i], xy[i + 1]]).buffer(width, resolution=8, cap_style=1))
    return as_multipolygon(unary_union(parts))


def eye_shapes(geom, xf, scale):
    eyes = []
    for eye in geom["eyes"].values():
        c = xf(np.array(eye["center"][:2]))
        rx = max(eye["radii"][0] * scale, 1.15)
        ry = max(eye["radii"][1] * scale, 1.55)
        eyes.append(ellipse_poly(c[0], c[1], rx, ry))
    return as_multipolygon(unary_union(eyes))


def mist_motif(geom, xf, scale):
    centers = np.array(geom["core"]["centerline"])
    xy = xf(centers[:, :2])
    curls = []
    for side, start in ((0, 8), (96, 104)):
        for j in range(5):
            i0 = (start + j * 14) % len(xy)
            pts = []
            for k in range(16):
                i = (i0 + k) % len(xy)
                prev = xy[(i - 1) % len(xy)]
                nxt = xy[(i + 1) % len(xy)]
                tang = nxt - prev
                nrm = np.array([-tang[1], tang[0]])
                nrm /= np.linalg.norm(nrm) + 1e-9
                # Keep curls outside the lobes.
                outward = xy[i] - np.array([42.5, 29.6])
                if np.dot(nrm, outward) < 0:
                    nrm = -nrm
                wave = 1.6 + 1.1 * math.sin(k * 0.55 + j)
                pts.append(xy[i] + nrm * wave)
            curls.append(LineString(pts).buffer(0.55, resolution=6, cap_style=1))
    return as_multipolygon(unary_union(curls))


def glyph_motif(geom, xf, scale, min_stroke):
    marks = []
    for mark in geom["glyph"]:
        if mark["scale"] < 0.05:
            continue
        tris = []
        for tri in mark["triangles_xy"]:
            pts = xf(np.array(tri))
            poly = Polygon(pts)
            if poly.is_valid and poly.area > 1e-5:
                tris.append(poly)
        if not tris:
            continue
        glyph = as_multipolygon(unary_union(tris))
        # Enlarge and thicken the etched marks so they read on a 0.4 mm nozzle.
        cx, cy = glyph.centroid.x, glyph.centroid.y
        from shapely import affinity

        glyph = affinity.scale(glyph, xfact=1.85, yfact=1.85, origin=(cx, cy))
        glyph = as_multipolygon(glyph.buffer(max(0.22, min_stroke * 0.28), resolution=6))
        if glyph.area >= 0.45:
            marks.append(glyph)
    if not marks:
        return MultiPolygon()
    return as_multipolygon(unary_union(marks))


def surge_motif(geom, xf, scale):
    parts = []
    for group, width in (("arcs", 0.72), ("filaments", 0.55), ("veins", 0.62)):
        for item in geom["surge"][group]:
            pts = np.array(item["centerline"])
            if len(pts) < 2:
                continue
            xy = xf(pts[:, :2])
            # Jagged lightning offset so Surge reads as arcs, not a soft halo.
            jagged = xy.copy()
            if len(jagged) > 3:
                tang = np.gradient(jagged, axis=0)
                nrm = np.column_stack([-tang[:, 1], tang[:, 0]])
                nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
                jagged = jagged + nrm * (0.55 * np.sin(np.linspace(0, 9 * np.pi, len(jagged)))[:, None])
            parts.append(LineString(jagged).buffer(width + 0.18, resolution=6, cap_style=1))
    for spark in geom["surge"]["sparks"]:
        c = xf(np.array(spark["center"][:2]))
        r = max(1.05, spark["radius"] * scale * 1.15)
        # Four-point spark diamond.
        diamond = Polygon(
            [
                (c[0], c[1] + r),
                (c[0] + r * 0.55, c[1]),
                (c[0], c[1] - r),
                (c[0] - r * 0.55, c[1]),
            ]
        )
        parts.append(diamond)
    return as_multipolygon(unary_union(parts))


def compile_motif(geom, xf, scale):
    cubes = []
    for cube in geom["compile"]:
        corners = xf(np.array(cube["corners_xy"]))
        hull = Polygon(corners).convex_hull
        if hull.area < 0.2:
            continue
        cubes.append(hull.buffer(0.18))
    return as_multipolygon(unary_union(cubes))


def card_border(card_w, card_h, corner, inset=1.7, width=1.15):
    outer = rounded_rect(card_w, card_h, corner).buffer(-inset)
    inner = rounded_rect(card_w, card_h, corner).buffer(-(inset + width))
    return as_multipolygon(outer.difference(inner))


def build_card(form, geom, args):
    w, h = args.card_width, args.card_height
    xf, scale = infie_card_transform(geom, w, h)
    base = rounded_rect(w, h, args.corner_radius)
    solid = extrude_poly(base, args.base_z)

    ribbon = loop_ribbon(geom, xf, scale)
    tail = tail_shape(geom, xf, scale)
    eyes = eye_shapes(geom, xf, scale)
    border = card_border(w, h, args.corner_radius)

    if form == "mist":
        motif = mist_motif(geom, xf, scale)
    elif form == "glyph":
        motif = glyph_motif(geom, xf, scale, args.min_stroke)
    elif form == "surge":
        motif = surge_motif(geom, xf, scale)
    else:
        motif = compile_motif(geom, xf, scale)

    mid = as_multipolygon(unary_union([ribbon, tail, border, motif]))
    # Keep mid relief inside the card.
    mid = as_multipolygon(mid.intersection(base.buffer(-0.6)))
    solid = union_all([solid, extrude_poly(mid, args.mid_z)])

    url = text_at("iSquared.dev", 5.8, w * 0.5, 6.3, min_stroke=args.min_stroke)
    label = text_at(FORM_LABEL[form], 4.6, w - 6.2, 49.2, min_stroke=args.min_stroke, align="right")
    mark = place_geom(i_squared_mark(6.2, args.min_stroke), 8.4, 47.4)
    # High-relief eyes and a crisp inner loop ridge.
    inner = loop_ribbon(geom, xf, scale, extra=-0.055)
    top = as_multipolygon(unary_union([url, label, mark, eyes, inner]))
    top = as_multipolygon(top.intersection(base.buffer(-0.7)))
    solid = union_all([solid, extrude_poly(top, args.top_z)])
    return solid


def figure_scale(geom, target_height):
    centers = np.array(geom["core"]["centerline"])
    tail = np.array(geom["tail"]["spine"])
    ys = np.concatenate([centers[:, 1], tail[:, 1]])
    src_h = ys.max() - ys.min()
    return target_height / src_h


def build_figure(geom, args, half=None):
    scale = figure_scale(geom, args.figure_height)
    centers = np.array(geom["core"]["centerline"]) * scale
    # Recenter: X/Z around origin, Y so the tail tip sits near 0 after later bed transform.
    radii = np.array(geom["core"]["radii"]) * scale
    tube_r = float(np.mean(radii))
    loop = tube_along_path(centers, tube_r, radial=20, closed=True)
    parts = [trimesh_to_manifold(loop)]

    for eye in geom["eyes"].values():
        c = np.array(eye["center"]) * scale
        r = np.array(eye["radii"]) * scale
        # Keep eyes printable and slightly proud of the loop.
        r = np.maximum(r, [1.45, 1.95, 1.25])
        parts.append(sphere_at(c, r, quality=20))
        # Eyes sit in the lobe openings. Printable bridges fuse them to the loop.
        nearest = centers[np.argmin(np.linalg.norm(centers - c, axis=1))]
        bridge = tube_along_path(np.vstack([c, nearest]), radius=1.15, radial=12, closed=False)
        parts.append(trimesh_to_manifold(bridge))

    spine = np.array(geom["tail"]["spine"]) * scale
    # Pull the tail root into the crossing so the plume stays fused to the loop.
    if len(spine) >= 2:
        spine = spine.copy()
        spine[0] = 0.25 * spine[0] + 0.75 * (centers[0] + centers[len(centers) // 2]) * 0.5
    tail = tube_along_path(spine, radius=3.8, radial=16, closed=False, radius_end=1.35)
    parts.append(trimesh_to_manifold(tail))
    # Side wisps keep the mist-plume silhouette from the source model.
    for sample in geom["tail"].get("wisp_samples", [])[:5]:
        wisp = np.array(sample) * scale
        if len(wisp) < 3:
            continue
        wisp[0] = spine[0]
        parts.append(
            trimesh_to_manifold(
                tube_along_path(wisp, radius=1.55, radial=10, closed=False, radius_end=0.7)
            )
        )

    body = union_all(parts)

    # Flatten the back so the figure prints on its back with a stable face.
    tm = manifold_to_trimesh(body)
    zmin = float(tm.bounds[0][2])
    flatten_z = zmin + 1.15
    cutter = m3d.Manifold.cube((400, 400, 40), center=True).translate([0, 0, flatten_z - 20])
    body = body - cutter

    # Socket under the crossing, aligned with XY center of mass.
    tm = manifold_to_trimesh(body)
    cog = tm.center_mass
    y_under = float(tm.bounds[0][1]) + 0.4
    socket_r = args.socket_diameter * 0.5
    # Teardrop socket: cylinder plus a 45-degree roof so a horizontal hole prints cleanly.
    hole = m3d.Manifold.cylinder(args.socket_depth + 1.2, socket_r, socket_r, 36)
    # Cylinder is +Z; rotate to +Y (underside upward into the figure).
    hole = hole.rotate([-90, 0, 0])
    hole = hole.translate([float(cog[0]), y_under - 0.2, float(cog[2])])
    roof = m3d.Manifold.cube((socket_r * 1.15, args.socket_depth + 1.2, socket_r * 1.15), center=True)
    roof = roof.translate(
        [float(cog[0]), y_under + args.socket_depth * 0.5, float(cog[2]) + socket_r * 0.72]
    )
    body = body - hole - roof

    if half in ("front", "back"):
        tm = manifold_to_trimesh(body)
        zmid = float(tm.bounds.mean(axis=0)[2])
        if half == "front":
            body = body.trim_by_plane([0, 0, 1], zmid)
            pin = m3d.Manifold.cylinder(2.8, 1.2, 1.2, 20)
            # Pins sit in the solid crossing so they stay fused to the half.
            body = body + pin.translate([float(cog[0]), float(cog[1]) + 1.5, zmid - 0.3])
        else:
            body = body.trim_by_plane([0, 0, -1], -zmid)
            socket = m3d.Manifold.cylinder(3.0, 1.3, 1.3, 20)
            body = body - socket.translate([float(cog[0]), float(cog[1]) + 1.5, zmid - 3.0])
        # A thin split-face plate keeps eyes, tail, and pins as one printable body.
        tm = manifold_to_trimesh(body)
        tris = [Polygon(face[:, :2]) for face in tm.triangles if Polygon(face[:, :2]).area > 1e-6]
        silhouette = unary_union(tris)
        plate = extrude_poly(as_multipolygon(silhouette).buffer(0.35), 1.15)
        if half == "front":
            plate = plate.translate([0, 0, zmid])
        else:
            plate = plate.translate([0, 0, zmid - 1.15])
        body = union_all([body, plate])

    # Print pose: back on the bed. Currently back is -Z; rotate so -Z becomes -? 
    # After flatten, min Z is the back. Rotate +90 deg about X so +Z becomes +Y? 
    # We want original -Z (back) to face the bed (-print Z), so print Z = original Z.
    # Already true if we just translate min Z to 0. Keep model Z as print Z.
    return translate_to_bed(body)


def build_accent(geom, args):
    scale = figure_scale(geom, args.figure_height)
    centers = np.array(geom["core"]["centerline"]) * scale
    # Flat halo that prints without supports and snaps around the loop.
    xy = centers[:, :2]
    line = LineString(np.vstack([xy, xy[0]]))
    tube_r = float(np.mean(geom["core"]["radii"]) * scale)
    # A filled infinity halo with lobe openings stays one printable body.
    halo = line.buffer(tube_r + 2.8, resolution=14)
    eyes = []
    for eye in geom["eyes"].values():
        c = np.array(eye["center"]) * scale
        eyes.append(ellipse_poly(c[0], c[1], 7.0, 9.2))
    ring = as_multipolygon(halo.difference(unary_union(eyes)))
    if ring.geom_type == "MultiPolygon":
        ring = max(ring.geoms, key=lambda g: g.area)
    solid = extrude_poly(ring, 2.2)
    return translate_to_bed(solid)


def build_base(args):
    w, d, h = args.base_width, 52.0, 12.0
    slab = extrude_poly(rounded_rect(w, d, 6.0), h)
    # Recessed well keeps the rod socket stable.
    well = m3d.Manifold.cylinder(1.2, 7.5, 7.5, 48).translate([w * 0.5, d * 0.52, h - 1.2])
    slab = slab - well
    socket = m3d.Manifold.cylinder(args.socket_depth, args.socket_diameter * 0.5, args.socket_diameter * 0.5, 36)
    socket = socket.translate([w * 0.5, d * 0.52, h - args.socket_depth])
    slab = slab - socket
    text = text_at("iSquared.dev", 6.0, w * 0.5, 12.5, min_stroke=0.8)
    letters = extrude_poly(text, 0.8).translate([0, 0, h])
    mark = extrude_poly(place_geom(i_squared_mark(7.0, 0.8), w * 0.5, 40.5), 0.8).translate([0, 0, h])
    solid = union_all([slab, letters, mark])
    return translate_to_bed(solid)


def build_gauge(args):
    holes = [3.15, 3.25, 3.35, 3.45]
    width, depth, height = 52.0, 16.0, 4.0
    plate = extrude_poly(rounded_rect(width, depth, 2.0), height)
    xs = np.linspace(8.0, width - 8.0, len(holes))
    for x, dia in zip(xs, holes):
        hole = m3d.Manifold.cylinder(height + 0.4, dia * 0.5, dia * 0.5, 36).translate(
            [float(x), 9.4, -0.2]
        )
        plate = plate - hole
        label = text_at(f"{dia:.2f}", 2.3, float(x), 3.3, min_stroke=0.45)
        plate = union_all([plate, extrude_poly(label, 0.6).translate([0, 0, height])])
    return translate_to_bed(plate)


def write_manifest(out: Path, args, written):
    manifest = {
        "generator": "scripts/generate.py",
        "card": {
            "width_mm": args.card_width,
            "height_mm": args.card_height,
            "corner_radius_mm": args.corner_radius,
            "base_z_mm": args.base_z,
            "mid_z_mm": args.mid_z,
            "top_z_mm": args.top_z,
            "min_stroke_mm": args.min_stroke,
        },
        "floating": {
            "rod_diameter_mm": args.rod_diameter,
            "socket_diameter_mm": args.socket_diameter,
            "socket_depth_mm": args.socket_depth,
            "figure_height_mm": args.figure_height,
            "base_width_mm": args.base_width,
        },
        "magnetic": {
            "base_mm": [args.mag_base_width, args.mag_base_depth, args.mag_base_height],
            "figure_width_mm": args.mag_figure_width,
            "tube_diameter_mm": args.mag_tube_diameter,
            "magnet_pocket_mm": [args.magnet_diameter, args.magnet_depth],
            "arch_band_mm": args.arch_band,
            "arch_thickness_mm": args.arch_thickness,
            "nfc_diameter_mm": args.nfc_diameter,
            "nfc_wall_mm": args.nfc_wall,
            "tether_diameter_mm": args.tether_diameter,
            "apex_above_deck_mm": args.apex_above_deck,
        },
        "files": written,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main():
    args = parse_args()
    if not (args.all or args.cards or args.floating or args.magnetic):
        args.all = True
    geom = load_geometry()
    written = []

    if args.all or args.cards:
        for form in FORMS:
            path = args.out / "cards" / f"infie-card-{form}.stl"
            print(f"building {path.name} ...")
            man = build_card(form, geom, args)
            tm = save_stl(man, path)
            written.append(
                {
                    "path": str(path.relative_to(ROOT)),
                    "bounds": tm.bounds.tolist(),
                    "volume_mm3": float(tm.volume),
                }
            )
            print(f"  wrote {path}  volume={tm.volume:.1f} mm^3  bounds={tm.bounds}")

    if args.all or args.floating:
        jobs = [
            ("floating/infie-floating-base.stl", lambda: build_base(args)),
            ("floating/infie-floating-figure.stl", lambda: build_figure(geom, args)),
            ("floating/infie-floating-figure-front.stl", lambda: build_figure(geom, args, "front")),
            ("floating/infie-floating-figure-back.stl", lambda: build_figure(geom, args, "back")),
            ("floating/infie-floating-accent.stl", lambda: build_accent(geom, args)),
            ("floating/rod-fit-test-gauge.stl", lambda: build_gauge(args)),
        ]
        for rel, builder in jobs:
            path = args.out / rel
            print(f"building {path.name} ...")
            man = builder()
            tm = save_stl(man, path)
            written.append(
                {
                    "path": str(path.relative_to(ROOT)),
                    "bounds": tm.bounds.tolist(),
                    "volume_mm3": float(tm.volume),
                }
            )
            print(f"  wrote {path}  volume={tm.volume:.1f} mm^3  bounds={tm.bounds}")

    if args.all or args.magnetic:
        from generate_magnetic import magnetic_jobs

        for rel, builder in magnetic_jobs(geom, args):
            path = args.out / rel
            print(f"building {path.name} ...")
            man = builder()
            tm = save_stl(man, path)
            written.append(
                {
                    "path": str(path.relative_to(ROOT)),
                    "bounds": tm.bounds.tolist(),
                    "volume_mm3": float(tm.volume),
                }
            )
            print(f"  wrote {path}  volume={tm.volume:.1f} mm^3  bounds={tm.bounds}")

    write_manifest(args.out, args, written)
    print("done")


if __name__ == "__main__":
    main()
