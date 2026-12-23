"""Shared mesh helpers for Infie printable generators."""

from __future__ import annotations

import json
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[1]
GEOM_PATH = ROOT / "assets" / "forms" / "infie-geometry.json"
FONT_BOLD = "/usr/share/fonts/truetype/macos/Inter-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf"

FORMS = ("mist", "glyph", "surge", "compile")
FORM_LABEL = {
    "mist": "MIST",
    "glyph": "GLYPH",
    "surge": "SURGE",
    "compile": "COMPILE",
}


def load_geometry(path: Path = GEOM_PATH) -> dict:
    return json.loads(path.read_text())


def as_multipolygon(geom):
    geom = make_valid(geom)
    if geom.is_empty:
        return MultiPolygon()
    if geom.geom_type == "Polygon":
        return MultiPolygon([geom])
    if geom.geom_type == "MultiPolygon":
        return geom
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
        return as_multipolygon(unary_union(polys)) if polys else MultiPolygon()
    return MultiPolygon()


def shapely_to_cross_section(geom) -> m3d.CrossSection:
    geom = as_multipolygon(geom)
    contours = []
    for poly in geom.geoms:
        if poly.is_empty or poly.area < 1e-6:
            continue
        poly = orient(poly, sign=1.0)
        # Manifold fills CCW exteriors; holes must stay CW.
        exterior = list(poly.exterior.coords)[:-1]
        if len(exterior) >= 3:
            contours.append(exterior)
        for hole in poly.interiors:
            ring = list(hole.coords)[:-1]
            if len(ring) >= 3:
                contours.append(ring)
    if not contours:
        return m3d.CrossSection()
    return m3d.CrossSection(contours)


def extrude_poly(geom, height: float) -> m3d.Manifold:
    cs = shapely_to_cross_section(geom)
    if cs.is_empty():
        return m3d.Manifold()
    return m3d.Manifold.extrude(cs, float(height))


def rounded_rect(width: float, height: float, radius: float) -> Polygon:
    radius = min(radius, width * 0.5 - 0.05, height * 0.5 - 0.05)
    inner = Polygon(
        [
            (radius, radius),
            (width - radius, radius),
            (width - radius, height - radius),
            (radius, height - radius),
        ]
    )
    return orient(inner.buffer(radius, resolution=12), sign=1.0)


def circle(x, y, r, n=48) -> Polygon:
    return Point(x, y).buffer(r, resolution=max(8, n // 4))


def ellipse_poly(x, y, rx, ry, n=48) -> Polygon:
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return Polygon(np.column_stack([x + rx * np.cos(ang), y + ry * np.sin(ang)]))


def text_polygons(text: str, size_mm: float, font_path: str = FONT_BOLD):
    prop = FontProperties(fname=font_path)
    path = TextPath((0, 0), text, size=size_mm, prop=prop)
    raw = path.to_polygons()
    polys = []
    for pts in raw:
        if len(pts) < 3:
            continue
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = make_valid(poly)
        if poly.is_empty:
            continue
        if poly.geom_type == "Polygon" and poly.area > 1e-6:
            polys.append(poly)
        elif poly.geom_type == "MultiPolygon":
            polys.extend([p for p in poly.geoms if p.area > 1e-6])
    if not polys:
        return MultiPolygon()
    # Glyph contours from TextPath are filled even-odd.
    geom = unary_union(polys)
    # Rebuild with even-odd by successive symmetric difference.
    acc = Polygon()
    for poly in sorted(polys, key=lambda p: -p.area):
        acc = acc.symmetric_difference(poly)
    return as_multipolygon(make_valid(acc))


def thicken_to_min_stroke(geom, min_stroke: float):
    """Offset out then in so hairline counters stay open while stems thicken."""
    geom = as_multipolygon(geom)
    if geom.is_empty:
        return geom
    grow = max(0.0, min_stroke * 0.08)
    if grow:
        geom = as_multipolygon(geom.buffer(grow, join_style=1, resolution=8))
    return geom


def place_geom(geom, x, y, scale=1.0, rotate_deg=0.0):
    from shapely import affinity

    g = geom
    if scale != 1.0:
        g = affinity.scale(g, xfact=scale, yfact=scale, origin=(0, 0))
    if rotate_deg:
        g = affinity.rotate(g, rotate_deg, origin=(0, 0))
    return affinity.translate(g, xoff=x, yoff=y)


def center_geom(geom):
    minx, miny, maxx, maxy = geom.bounds
    return place_geom(geom, -(minx + maxx) * 0.5, -(miny + maxy) * 0.5)


def text_at(text, size_mm, x, y, min_stroke=0.8, align="center"):
    geom = text_polygons(text, size_mm)
    geom = thicken_to_min_stroke(geom, min_stroke)
    minx, miny, maxx, maxy = geom.bounds
    if align == "center":
        geom = place_geom(geom, x - (minx + maxx) * 0.5, y - (miny + maxy) * 0.5)
    elif align == "left":
        geom = place_geom(geom, x - minx, y - (miny + maxy) * 0.5)
    elif align == "right":
        geom = place_geom(geom, x - maxx, y - (miny + maxy) * 0.5)
    return geom


def i_squared_mark(size_mm=6.4, min_stroke=0.8):
    i = text_polygons("i", size_mm)
    two = text_polygons("2", size_mm * 0.62)
    i = thicken_to_min_stroke(i, min_stroke)
    two = thicken_to_min_stroke(two, min_stroke)
    ib = i.bounds
    tb = two.bounds
    two = place_geom(two, ib[2] + 0.35 - tb[0], ib[3] - tb[1] - (tb[3] - tb[1]) * 0.15)
    return as_multipolygon(unary_union([i, two]))


def manifold_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    faces = np.asarray(mesh.tri_verts)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    tm.remove_unreferenced_vertices()
    return tm


def trimesh_to_manifold(tm: trimesh.Trimesh) -> m3d.Manifold:
    mesh = m3d.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    man = m3d.Manifold(mesh)
    if man.status() != m3d.Error.NoError:
        tm = tm.copy()
        tm.process(validate=True)
        trimesh.repair.fix_normals(tm)
        trimesh.repair.fill_holes(tm)
        mesh = m3d.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
        man = m3d.Manifold(mesh)
    if man.status() != m3d.Error.NoError:
        raise RuntimeError(f"Manifold conversion failed: {man.status()}")
    return man


def union_all(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    if not parts:
        return m3d.Manifold()
    acc = parts[0]
    for part in parts[1:]:
        acc = acc + part
    return acc


def save_stl(man: m3d.Manifold, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tm = manifold_to_trimesh(man)
    parts = [p for p in tm.split(only_watertight=False) if abs(p.volume) > 1.0]
    if parts:
        tm = trimesh.util.concatenate(parts) if len(parts) > 1 else parts[0]
    if tm.volume < 0:
        tm.invert()
    tm.export(path)
    return tm


def translate_to_bed(man: m3d.Manifold) -> m3d.Manifold:
    tm = manifold_to_trimesh(man)
    mn = tm.bounds[0]
    return man.translate([-float(mn[0]), -float(mn[1]), -float(mn[2])])


def tube_along_path(path, radius, radial=18, closed=False, radius_end=None):
    path = np.asarray(path, dtype=np.float64)
    if closed and radius_end is None:
        from shapely.geometry import Point

        if np.linalg.norm(path[0] - path[-1]) > 1e-6:
            path = np.vstack([path, path[0]])
        poly = Point(0, 0).buffer(float(radius), resolution=max(6, radial // 4))
        tm = trimesh.creation.sweep_polygon(poly, path)
        trimesh.repair.fix_normals(tm)
        if tm.volume < 0:
            tm.invert()
        return tm
    if closed and np.linalg.norm(path[0] - path[-1]) > 1e-6:
        path = np.vstack([path, path[0]])
    n = len(path)
    tangents = np.zeros_like(path)
    tangents[1:-1] = path[2:] - path[:-2]
    tangents[0] = path[1] - path[0]
    tangents[-1] = path[-1] - path[-2]
    if closed:
        tangents[0] = path[1] - path[-2]
        tangents[-1] = tangents[0]
    norms = np.linalg.norm(tangents, axis=1, keepdims=True)
    tangents = tangents / np.clip(norms, 1e-9, None)

    # Initial normal
    t0 = tangents[0]
    helper = np.array([0.0, 0.0, 1.0]) if abs(t0[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    normal = np.cross(t0, helper)
    normal /= np.linalg.norm(normal)
    binormal = np.cross(t0, normal)
    binormal /= np.linalg.norm(binormal)

    rings = []
    radii = np.linspace(radius, radius if radius_end is None else radius_end, n)
    for i in range(n):
        t = tangents[i]
        # Parallel transport
        v = np.cross(tangents[i - 1] if i else t, t)
        if np.linalg.norm(v) > 1e-8:
            v /= np.linalg.norm(v)
            c = float(np.clip(np.dot(tangents[i - 1] if i else t, t), -1, 1))
            # Rodrigues
            normal = (
                normal * c
                + np.cross(v, normal) * np.linalg.norm(np.cross(tangents[i - 1] if i else t, t))
                + v * np.dot(v, normal) * (1 - c)
            )
        normal = normal - t * np.dot(normal, t)
        normal /= np.linalg.norm(normal)
        binormal = np.cross(t, normal)
        binormal /= np.linalg.norm(binormal)
        ang = np.linspace(0, 2 * np.pi, radial, endpoint=False)
        ring = path[i] + radii[i] * (
            np.cos(ang)[:, None] * normal + np.sin(ang)[:, None] * binormal
        )
        rings.append(ring)
    rings = np.asarray(rings)
    verts = rings.reshape(-1, 3)
    faces = []
    segs = n - 1 if not closed else n - 1
    for i in range(segs):
        for j in range(radial):
            a = i * radial + j
            b = i * radial + (j + 1) % radial
            c = (i + 1) * radial + j
            d = (i + 1) * radial + (j + 1) % radial
            faces.append([a, c, b])
            faces.append([b, c, d])
    if not closed:
        # Caps
        c0 = len(verts)
        c1 = c0 + 1
        verts = np.vstack([verts, path[0], path[-1]])
        for j in range(radial):
            faces.append([c0, (j + 1) % radial, j])
            base = (n - 1) * radial
            faces.append([c1, base + j, base + (j + 1) % radial])
    tm = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=True)
    trimesh.repair.fix_normals(tm)
    if tm.volume < 0:
        tm.invert()
    return tm


def variable_tube(path, radii, radial=36, closed=False):
    """High-resolution tube with a radius at every path sample."""
    path = np.asarray(path, dtype=np.float64)
    radii = np.asarray(radii, dtype=np.float64)
    if closed and np.linalg.norm(path[0] - path[-1]) > 1e-6:
        path = np.vstack([path, path[0]])
        radii = np.append(radii, radii[0])
    n = len(path)
    tangents = np.zeros_like(path)
    tangents[1:-1] = path[2:] - path[:-2]
    tangents[0] = path[1] - path[0]
    tangents[-1] = path[-1] - path[-2]
    if closed:
        tangents[0] = path[1] - path[-2]
        tangents[-1] = tangents[0]
    norms = np.linalg.norm(tangents, axis=1, keepdims=True)
    tangents = tangents / np.clip(norms, 1e-9, None)

    t0 = tangents[0]
    helper = np.array([0.0, 0.0, 1.0]) if abs(t0[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    normal = np.cross(t0, helper)
    normal /= np.linalg.norm(normal)
    binormal = np.cross(t0, normal)
    binormal /= np.linalg.norm(binormal)

    rings = []
    for i in range(n):
        t = tangents[i]
        prev = tangents[i - 1] if i else t
        v = np.cross(prev, t)
        if np.linalg.norm(v) > 1e-8:
            v /= np.linalg.norm(v)
            c = float(np.clip(np.dot(prev, t), -1, 1))
            normal = (
                normal * c
                + np.cross(v, normal) * np.linalg.norm(np.cross(prev, t))
                + v * np.dot(v, normal) * (1 - c)
            )
        normal = normal - t * np.dot(normal, t)
        normal /= np.linalg.norm(normal)
        binormal = np.cross(t, normal)
        binormal /= np.linalg.norm(binormal)
        ang = np.linspace(0, 2 * np.pi, radial, endpoint=False)
        ring = path[i] + float(radii[i]) * (
            np.cos(ang)[:, None] * normal + np.sin(ang)[:, None] * binormal
        )
        rings.append(ring)
    if closed:
        # Reuse the first ring at the seam so the closed tube shares vertices.
        rings[-1] = rings[0]
    rings = np.asarray(rings)
    verts = rings.reshape(-1, 3)
    faces = []
    segs = n - 1
    for i in range(segs):
        for j in range(radial):
            a = i * radial + j
            b = i * radial + (j + 1) % radial
            c = (i + 1) * radial + j
            d = (i + 1) * radial + (j + 1) % radial
            faces.append([a, c, b])
            faces.append([b, c, d])
    if not closed:
        c0 = len(verts)
        c1 = c0 + 1
        verts = np.vstack([verts, path[0], path[-1]])
        for j in range(radial):
            faces.append([c0, (j + 1) % radial, j])
            base = (n - 1) * radial
            faces.append([c1, base + j, base + (j + 1) % radial])
    tm = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=True)
    trimesh.repair.fix_normals(tm)
    if tm.volume < 0:
        tm.invert()
    return tm


def sphere_at(center, radii, quality=24):
    man = m3d.Manifold.sphere(1.0, quality)
    man = man.scale(list(map(float, radii)))
    return man.translate(list(map(float, center)))


def cylinder_z(radius, height, quality=48):
    return m3d.Manifold.cylinder(height, radius, radius, quality)
