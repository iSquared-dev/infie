#!/usr/bin/env python3
"""Render top-down and angled PNG previews of the printable Infie designs."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STL = ROOT / "stl"
OUT = ROOT / "previews"

FORM_COLORS = {
    "mist": np.array([41, 196, 184], dtype=np.float64),
    "glyph": np.array([86, 224, 196], dtype=np.float64),
    "surge": np.array([120, 226, 255], dtype=np.float64),
    "compile": np.array([48, 214, 198], dtype=np.float64),
}


def look_at(eye, target, up=np.array([0.0, 0.0, 1.0])):
    eye = np.asarray(eye, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    f = target - eye
    f /= np.linalg.norm(f)
    up = up / np.linalg.norm(up)
    s = np.cross(f, up)
    if np.linalg.norm(s) < 1e-8:
        up = np.array([0.0, 1.0, 0.0])
        s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    t = np.eye(4)
    t[:3, 3] = -eye
    return m @ t


def rasterize(meshes, colors, eye, target, size=(1100, 780), fov=28.0, bg=(12, 16, 22), up=None):
    width, height = size
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:] = bg
    zbuf = np.full((height, width), np.inf)
    view = look_at(eye, target, up=np.array([0.0, 0.0, 1.0]) if up is None else up)
    aspect = width / height
    f = 1.0 / np.tan(np.deg2rad(fov) * 0.5)
    light = np.array([0.35, -0.55, 0.75])
    light /= np.linalg.norm(light)

    for mesh, base in zip(meshes, colors):
        verts = mesh.vertices
        homo = np.hstack([verts, np.ones((len(verts), 1))])
        cam = (view @ homo.T).T[:, :3]
        # perspective
        z = -cam[:, 2]
        z = np.clip(z, 1e-4, None)
        x = (cam[:, 0] * f / aspect) / z
        y = (cam[:, 1] * f) / z
        sx = (x * 0.5 + 0.5) * (width - 1)
        sy = (1.0 - (y * 0.5 + 0.5)) * (height - 1)
        faces = mesh.faces
        vnormals = np.asarray(mesh.vertex_normals, dtype=np.float64)
        metallic = float(np.mean(base) > 190.0 and np.ptp(base) < 24.0)
        view_dir = np.asarray(eye, dtype=np.float64) - np.asarray(target, dtype=np.float64)
        view_dir /= np.linalg.norm(view_dir) + 1e-9
        half = light + view_dir
        half /= np.linalg.norm(half) + 1e-9
        for fi, face in enumerate(faces):
            pts = np.column_stack([sx[face], sy[face]])
            zz = z[face]
            if np.any(zz <= 0.05):
                continue
            minx = max(int(np.floor(pts[:, 0].min())), 0)
            maxx = min(int(np.ceil(pts[:, 0].max())), width - 1)
            miny = max(int(np.floor(pts[:, 1].min())), 0)
            maxy = min(int(np.ceil(pts[:, 1].max())), height - 1)
            if minx >= maxx or miny >= maxy:
                continue
            v0, v1, v2 = pts
            area = (v1[0] - v0[0]) * (v2[1] - v0[1]) - (v2[0] - v0[0]) * (v1[1] - v0[1])
            if abs(area) < 1e-8:
                continue
            xs = np.arange(minx, maxx + 1)
            ys = np.arange(miny, maxy + 1)
            xx, yy = np.meshgrid(xs, ys)
            w0 = (v1[0] - xx) * (v2[1] - yy) - (v2[0] - xx) * (v1[1] - yy)
            w1 = (v2[0] - xx) * (v0[1] - yy) - (v0[0] - xx) * (v2[1] - yy)
            w2 = (v0[0] - xx) * (v1[1] - yy) - (v1[0] - xx) * (v0[1] - yy)
            if area < 0:
                w0, w1, w2, area_s = -w0, -w1, -w2, -area
            else:
                area_s = area
            mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not np.any(mask):
                continue
            bw0 = w0 / area_s
            bw1 = w1 / area_s
            bw2 = w2 / area_s
            depth = bw0 * zz[0] + bw1 * zz[1] + bw2 * zz[2]
            sub = zbuf[miny : maxy + 1, minx : maxx + 1]
            closer = mask & (depth < sub)
            if not np.any(closer):
                continue
            n = (
                bw0[..., None] * vnormals[face[0]]
                + bw1[..., None] * vnormals[face[1]]
                + bw2[..., None] * vnormals[face[2]]
            )
            n_len = np.linalg.norm(n, axis=2, keepdims=True)
            n = n / np.clip(n_len, 1e-9, None)
            ndotl = np.clip(np.sum(n * light, axis=2), 0.0, 1.0)
            ndoth = np.clip(np.sum(n * half, axis=2), 0.0, 1.0)
            shade = 0.26 + 0.74 * ndotl
            spec = (ndoth ** (56.0 if metallic else 22.0)) * (0.55 if metallic else 0.16)
            col = np.clip(base * shade[..., None] + 255.0 * spec[..., None], 0, 255)
            sub[closer] = depth[closer]
            tile = img[miny : maxy + 1, minx : maxx + 1]
            tile[closer] = col[closer]
    return Image.fromarray(img)


def colorize_card(mesh: trimesh.Trimesh, form: str):
    z = mesh.triangles_center[:, 2]
    colors = np.zeros((len(mesh.faces), 3))
    colors[z < 1.45] = [28, 32, 38]
    colors[(z >= 1.45) & (z < 2.25)] = FORM_COLORS[form]
    colors[z >= 2.25] = [236, 242, 246]
    # Split into three meshes for the rasterizer's per-mesh color.
    parts = []
    cols = []
    for lo, hi, col in (
        (-0.1, 1.45, [28, 32, 38]),
        (1.45, 2.25, FORM_COLORS[form]),
        (2.25, 4.0, [236, 242, 246]),
    ):
        mask = (z >= lo) & (z < hi)
        if not np.any(mask):
            continue
        sub = mesh.submesh([np.where(mask)[0]], append=True)
        parts.append(sub)
        cols.append(np.array(col, dtype=np.float64))
    return parts, cols


def frame_camera(meshes, mode="angled"):
    bounds = np.array([m.bounds for m in meshes])
    mn = bounds[:, 0].min(axis=0)
    mx = bounds[:, 1].max(axis=0)
    center = (mn + mx) * 0.5
    span = float(np.linalg.norm(mx - mn))
    if mode == "top":
        eye = center + np.array([0.0, -0.02, span * 1.35])
        target = center
        up = np.array([0.0, 1.0, 0.0])
    else:
        eye = center + np.array([span * 0.72, -span * 1.15, span * 0.82])
        target = center
        up = np.array([0.0, 0.0, 1.0])
    return eye, target, up


def caption(img: Image.Image, text: str) -> Image.Image:
    canvas = Image.new("RGB", (img.width, img.height + 42), (12, 16, 22))
    canvas.paste(img, (0, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    draw.text((16, img.height + 10), text, fill=(220, 230, 236), font=font)
    return canvas


def load(path: Path) -> trimesh.Trimesh:
    mesh = trimesh.load(path, force="mesh")
    mesh.remove_unreferenced_vertices()
    return mesh


def render_card(form: str):
    mesh = load(STL / "cards" / f"infie-card-{form}.stl")
    parts, cols = colorize_card(mesh, form)
    eye, target, up = frame_camera([mesh], "top")
    top = caption(rasterize(parts, cols, eye, target, size=(1000, 680), fov=26, up=up), f"Infie {form.title()} card — top")
    eye, target, up = frame_camera([mesh], "angled")
    ang = caption(
        rasterize(parts, cols, eye, target, size=(1000, 680), fov=28, up=np.array([0.0, 1.0, 0.0])),
        f"Infie {form.title()} card — angled",
    )
    top.save(OUT / f"card-{form}-top.png")
    ang.save(OUT / f"card-{form}-angled.png")
    print("wrote", form, "card previews")


def assemble_floating():
    base = load(STL / "floating" / "infie-floating-base.stl")
    figure = load(STL / "floating" / "infie-floating-figure.stl")
    accent = load(STL / "floating" / "infie-floating-accent.stl")
    # Figure STL is print-oriented on its back. Stand it up for the preview:
    # print Z (depth) becomes display Y-forward, print Y becomes display Z.
    # Print pose is back-on-bed (X width, Y height, Z depth). Stand Infie up.
    stand = trimesh.transformations.rotation_matrix(np.deg2rad(90), [1, 0, 0])
    figure = figure.copy()
    figure.apply_transform(stand)
    accent = accent.copy()
    accent.apply_transform(stand)
    base.apply_translation(-base.bounds[0])
    rod_h = 52.0
    rod = trimesh.creation.cylinder(radius=1.5, height=rod_h, sections=24)
    rod_top = 12.0 + rod_h
    rod.apply_translation([38.0, 27.0, 12.0 + rod_h * 0.5])
    figure.apply_translation(-figure.centroid)
    # Socket is on the underside; sit the figure so the rod enters from below.
    fig_min_z = figure.bounds[0][2]
    figure.apply_translation([38.0, 27.0, rod_top + 2.0 - fig_min_z])
    accent.apply_translation(-accent.centroid)
    accent.apply_translation([38.0, 22.4, figure.centroid[2]])
    return [base, rod, figure, accent]


def render_floating():
    parts = assemble_floating()
    cols = [
        np.array([32, 36, 42], dtype=np.float64),
        np.array([190, 220, 230], dtype=np.float64),
        np.array([46, 196, 186], dtype=np.float64),
        np.array([210, 236, 240], dtype=np.float64),
    ]
    eye, target, up = frame_camera(parts, "top")
    top = caption(rasterize(parts, cols, eye, target, size=(1000, 780), fov=30, up=up), "Floating Infie stand — top")
    eye, target, up = frame_camera(parts, "angled")
    ang = caption(
        rasterize(parts, cols, eye, target, size=(1000, 780), fov=30, up=up),
        "Floating Infie stand — angled",
    )
    top.save(OUT / "floating-stand-top.png")
    ang.save(OUT / "floating-stand-angled.png")
    bounds = np.array([m.bounds for m in parts])
    mn = bounds[:, 0].min(axis=0)
    mx = bounds[:, 1].max(axis=0)
    center = (mn + mx) * 0.5
    span = float(np.linalg.norm(mx - mn))
    front_eye = center + np.array([0.0, -span * 1.45, span * 0.12])
    front = caption(
        rasterize(parts, cols, front_eye, center, size=(1000, 780), fov=30, up=np.array([0.0, 0.0, 1.0])),
        "Floating Infie stand — front",
    )
    front.save(OUT / "floating-stand-front.png")
    print("wrote floating previews")

    # Individual part previews help inspection.
    for name in (
        "infie-floating-base",
        "infie-floating-figure",
        "infie-floating-accent",
        "rod-fit-test-gauge",
    ):
        mesh = load(STL / "floating" / f"{name}.stl")
        eye, target, up = frame_camera([mesh], "angled")
        img = caption(
            rasterize([mesh], [np.array([70, 200, 196])], eye, target, size=(900, 680), up=up),
            name,
        )
        img.save(OUT / f"{name}-angled.png")


def assemble_magnetic():
    base = load(STL / "magnetic" / "infie-mag-base.stl")
    arch = load(STL / "magnetic" / "infie-mag-arch.stl")
    figure = load(STL / "magnetic" / "infie-mag-figure.stl")
    base.apply_translation(-base.bounds[0])
    deck = float(base.bounds[1][2])
    # Arch prints flat on its side: stand it up so thickness becomes depth.
    arch = arch.copy()
    arch.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(90), [1, 0, 0]))
    arch.apply_translation(-arch.bounds[0])
    arch_x = (base.bounds[1][0] - (arch.bounds[1][0] - arch.bounds[0][0])) * 0.5
    arch.apply_translation([arch_x, base.bounds[1][1] - 16.0, deck - 6.0])
    figure = figure.copy()
    figure.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(90), [1, 0, 0]))
    figure_shift = -figure.bounds[0].copy()
    figure.apply_translation(figure_shift)
    silver = standing_silver(figure_shift)
    # Place a 9 mm air gap between Infie's crest tops and the arch underside.
    crown = arch.vertices[arch.vertices[:, 2] > arch.bounds[1][2] - 18.0]
    underside = float(crown[:, 2].min())
    fig_x = (base.bounds[1][0] - (figure.bounds[1][0] - figure.bounds[0][0])) * 0.5
    fig_y = 30.0
    fig_z = underside - 9.0 - (figure.bounds[1][2] - figure.bounds[0][2])
    figure.apply_translation([fig_x, fig_y, fig_z])
    tail_z = float(figure.bounds[0][2])
    gap = max(8.0, tail_z - deck)
    line = trimesh.creation.cylinder(radius=0.12, height=gap, sections=10)
    line.apply_translation([base.bounds[1][0] * 0.5, fig_y + 8.0, deck + gap * 0.5])
    placed = []
    for piece in silver:
        piece = piece.copy()
        piece.apply_translation([fig_x, fig_y, fig_z])
        placed.append(piece)
    return [base, arch, figure, line, *placed]


def standing_silver(figure_shift):
    """Place the silver accent on the printed figure, then stand both up."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from generate_magnetic import magnetic_figure_model, silver_accent_model
    from meshlib import load_geometry, manifold_to_trimesh

    class Args:
        mag_figure_width = 83.0
        mag_tube_diameter = 10.4
        magnet_diameter = 6.25
        tether_diameter = 1.2

    geom = load_geometry()
    args = Args()
    shift = -manifold_to_trimesh(magnetic_figure_model(geom, args)).bounds[0]
    stand = trimesh.transformations.rotation_matrix(np.deg2rad(90), [1, 0, 0])
    pieces = []
    for man in silver_accent_model(geom, args):
        mesh = manifold_to_trimesh(man)
        mesh.apply_translation(shift)
        mesh.apply_transform(stand)
        mesh.apply_translation(figure_shift)
        pieces.append(mesh)
    return pieces


def render_magnetic():
    parts = assemble_magnetic()
    cols = [
        np.array([32, 36, 42], dtype=np.float64),
        np.array([58, 66, 74], dtype=np.float64),
        np.array([46, 196, 186], dtype=np.float64),
        np.array([210, 230, 236], dtype=np.float64),
    ]
    cols.extend([np.array([214, 220, 226], dtype=np.float64)] * (len(parts) - 4))
    eye, target, up = frame_camera(parts, "angled")
    ang = caption(
        rasterize(parts, cols, eye, target, size=(1000, 860), fov=30, up=up),
        "Magnetic Infie stand — angled",
    )
    ang.save(OUT / "magnetic-stand-angled.png")
    bounds = np.array([m.bounds for m in parts])
    mn = bounds[:, 0].min(axis=0)
    mx = bounds[:, 1].max(axis=0)
    center = (mn + mx) * 0.5
    span = float(np.linalg.norm(mx - mn))
    front_eye = center + np.array([0.0, -span * 1.45, span * 0.08])
    front = caption(
        rasterize(parts, cols, front_eye, center, size=(1000, 860), fov=30, up=np.array([0.0, 0.0, 1.0])),
        "Magnetic Infie stand — front",
    )
    front.save(OUT / "magnetic-stand-front.png")
    print("wrote magnetic previews")
    for name in (
        "infie-mag-base",
        "infie-mag-arch",
        "infie-mag-figure",
        "infie-mag-nfc-cap",
        "magnet-fit-test-gauge",
        "infie-mag-silver-accent",
    ):
        mesh = load(STL / "magnetic" / f"{name}.stl")
        eye, target, up = frame_camera([mesh], "angled")
        color = np.array([214, 220, 226] if "silver" in name else [70, 200, 196], dtype=np.float64)
        img = caption(
            rasterize([mesh], [color], eye, target, size=(900, 680), up=up),
            name,
        )
        img.save(OUT / f"{name}-angled.png")
    render_magnetic_xray()
    render_magnetic_closeup()


def render_magnetic_closeup():
    parts = assemble_magnetic()
    figure = parts[2]
    silver = parts[4:]
    focus = [figure, *silver]
    cols = [np.array([46, 196, 186], dtype=np.float64)]
    cols.extend([np.array([214, 220, 226], dtype=np.float64)] * len(silver))
    bounds = figure.bounds
    # Frame the eyes, the over-under crossing, and the upper braided tail together.
    center = np.array([
        0.5 * (bounds[0][0] + bounds[1][0]),
        0.5 * (bounds[0][1] + bounds[1][1]),
        bounds[0][2] + 46.0,
    ])
    # Three-quarter view so the over-under gap, silver seats, and full braid all read.
    eye = center + np.array([46.0, -118.0, 4.0])
    img = caption(
        rasterize(focus, cols, eye, center, size=(1600, 1280), fov=38, up=np.array([0.0, 0.0, 1.0])),
        "Magnetic Infie close-up — over-under crossing, silver accents, braided tail",
    )
    img.save(OUT / "magnetic-stand-closeup.png")
    print("wrote magnetic close-up preview")


def render_magnetic_xray():
    """Cutaway preview of the hidden crest and arch magnet slots."""
    figure = load(STL / "magnetic" / "infie-mag-figure.stl")
    arch = load(STL / "magnetic" / "infie-mag-arch.stl")
    fig_cavs = [p for p in figure.split(only_watertight=False) if p.volume < -1]
    arch_cavs = [p for p in arch.split(only_watertight=False) if p.volume < -1]
    # Slice through the shared slot mid-plane so the hidden pockets read clearly.
    fig_z = float(np.mean([c.bounds[:, 2].mean() for c in fig_cavs])) if fig_cavs else 6.0
    arch_z = 4.6
    # Keep the lower half so the hidden slots read as open pockets in the cutaway.
    fig_cut = figure.slice_plane([0, 0, fig_z], [0, 0, -1])
    arch_cut = arch.slice_plane([0, 0, arch_z], [0, 0, -1])
    meshes = []
    cols = []
    if fig_cut is not None and len(fig_cut.faces):
        meshes.append(fig_cut)
        cols.append(np.array([46, 196, 186], dtype=np.float64))
    if arch_cut is not None and len(arch_cut.faces):
        arch_cut = arch_cut.copy()
        arch_cut.apply_translation([0, -20, 40])
        meshes.append(arch_cut)
        cols.append(np.array([90, 100, 110], dtype=np.float64))
    for cav in fig_cavs:
        box = cav.convex_hull
        meshes.append(box)
        cols.append(np.array([230, 190, 70], dtype=np.float64))
    for cav in arch_cavs:
        box = cav.convex_hull
        box.apply_translation([0, -20, 40])
        meshes.append(box)
        cols.append(np.array([230, 190, 70], dtype=np.float64))
    eye, target, up = frame_camera(meshes, "angled")
    img = caption(
        rasterize(meshes, cols, eye, target, size=(1100, 780), fov=30, up=up),
        "Hidden 6x3 mm magnets — figure slots and stacked arch pairs",
    )
    img.save(OUT / "magnetic-stand-xray.png")
    print("wrote magnetic xray preview")


def render_sheet():
    tiles = []
    for form in ("mist", "glyph", "surge", "compile"):
        tiles.append(Image.open(OUT / f"card-{form}-angled.png"))
    tiles.append(Image.open(OUT / "floating-stand-angled.png"))
    tiles.append(Image.open(OUT / "magnetic-stand-angled.png"))
    w = max(t.width for t in tiles)
    h = sum(t.height for t in tiles) + 16 * (len(tiles) - 1)
    sheet = Image.new("RGB", (w, h), (12, 16, 22))
    y = 0
    for tile in tiles:
        sheet.paste(tile, (0, y))
        y += tile.height + 16
    sheet.save(OUT / "overview-sheet.png")
    print("wrote overview sheet")


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    OUT = args.out
    OUT.mkdir(parents=True, exist_ok=True)
    for form in ("mist", "glyph", "surge", "compile"):
        render_card(form)
    render_floating()
    render_magnetic()
    render_sheet()


if __name__ == "__main__":
    main()
