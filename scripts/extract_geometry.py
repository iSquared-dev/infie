#!/usr/bin/env python3
"""Extract Infie's printable form geometry from the companion GLB exports.

The source GLBs live in the i2 Companion app. This script writes compact JSON
assets so the infie repo can regenerate STLs without that checkout.

Default source (read-only):
  apps/i2-companion/assets/infie/   in DavidJGrimsley/mrdj-dev-suite @ i2-companion
  assets/infie/                     in iSquared-dev/companion
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "assets" / "forms"


def read_glb(path: Path):
    data = path.read_bytes()
    json_len = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + json_len])
    bin_off = 20 + json_len
    bin_len = struct.unpack_from("<I", data, bin_off)[0]
    blob = data[bin_off + 8 : bin_off + 8 + bin_len]
    return gltf, blob


def accessor_np(gltf, blob, idx):
    acc = gltf["accessors"][idx]
    view = gltf["bufferViews"][acc["bufferView"]]
    if view.get("byteStride"):
        raise ValueError(f"strided bufferView in accessor {idx}")
    offset = (view.get("byteOffset") or 0) + (acc.get("byteOffset") or 0)
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    dtype = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[
        acc["componentType"]
    ]
    arr = np.frombuffer(blob, dtype=dtype, count=acc["count"] * ncomp, offset=offset)
    return arr.reshape(acc["count"], ncomp) if ncomp > 1 else arr.copy()


def quat_matrix(q):
    x, y, z, w = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    t = np.eye(4)
    if "translation" in node:
        t[:3, 3] = node["translation"]
    if "rotation" in node:
        t[:3, :3] = quat_matrix(node["rotation"])
    if "scale" in node:
        t[:3, :3] *= np.array(node["scale"], dtype=np.float64)
    return t


def world_matrices(gltf):
    nodes = gltf["nodes"]
    mats = [None] * len(nodes)

    def rec(i, parent):
        mats[i] = parent @ node_matrix(nodes[i])
        for child in nodes[i].get("children") or []:
            rec(child, mats[i])

    for root in gltf["scenes"][0]["nodes"]:
        rec(root, np.eye(4))
    return mats


def transform_points(mat, pts):
    homo = np.hstack([pts, np.ones((len(pts), 1))])
    return (mat @ homo.T).T[:, :3]


def mesh_arrays(gltf, blob, mesh_index):
    prim = gltf["meshes"][mesh_index]["primitives"][0]
    pos = accessor_np(gltf, blob, prim["attributes"]["POSITION"]).astype(np.float64)
    uv = None
    if "TEXCOORD_0" in prim["attributes"]:
        uv = accessor_np(gltf, blob, prim["attributes"]["TEXCOORD_0"]).astype(np.float64)
    idx = None
    if "indices" in prim:
        idx = accessor_np(gltf, blob, prim["indices"]).astype(np.int32)
    return pos, uv, idx


def animation_tracks(gltf, blob):
    if not gltf.get("animations"):
        return {}
    anim = gltf["animations"][0]
    names = {i: n.get("name") for i, n in enumerate(gltf["nodes"])}
    tracks = {}
    for channel in anim["channels"]:
        name = names[channel["target"]["node"]]
        path = channel["target"]["path"]
        sampler = anim["samplers"][channel["sampler"]]
        times = accessor_np(gltf, blob, sampler["input"]).astype(np.float64)
        values = accessor_np(gltf, blob, sampler["output"]).astype(np.float64)
        tracks.setdefault(name, {})[path] = {"t": times, "v": values}
    return tracks


def sample_track(track, time):
    times = track["t"]
    values = track["v"]
    if time <= times[0]:
        return values[0]
    if time >= times[-1]:
        return values[-1]
    i = int(np.searchsorted(times, time) - 1)
    span = times[i + 1] - times[i]
    u = 0.0 if span <= 1e-9 else (time - times[i]) / span
    a, b = values[i], values[i + 1]
    if a.shape[-1] == 4 and values.ndim == 2:
        # nlerp is enough for extraction; glyph/cube rotations are smooth.
        q = (1 - u) * a + u * b
        n = np.linalg.norm(q)
        return q / n if n else a
    return (1 - u) * a + u * b


def node_trs_at(node, tracks, time):
    name = node.get("name")
    tr = tracks.get(name, {})
    translation = (
        sample_track(tr["translation"], time)
        if "translation" in tr
        else np.array(node.get("translation") or [0, 0, 0], dtype=np.float64)
    )
    rotation = (
        sample_track(tr["rotation"], time)
        if "rotation" in tr
        else np.array(node.get("rotation") or [0, 0, 0, 1], dtype=np.float64)
    )
    scale = (
        sample_track(tr["scale"], time)
        if "scale" in tr
        else np.array(node.get("scale") or [1, 1, 1], dtype=np.float64)
    )
    return translation, rotation, scale


def trs_matrix(translation, rotation, scale):
    m = np.eye(4)
    m[:3, :3] = quat_matrix(rotation) * np.array(scale, dtype=np.float64)
    m[:3, 3] = translation
    return m


def parent_world_without_node(gltf, mats, node_index):
    parent = None
    for i, node in enumerate(gltf["nodes"]):
        if node_index in (node.get("children") or []):
            parent = i
            break
    if parent is None:
        # scene root
        return np.eye(4)
    return mats[parent]


def extract_centerline(gltf, blob, mats):
    node_i = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "Infinity_Core")
    pos, uv, _ = mesh_arrays(gltf, blob, gltf["nodes"][node_i]["mesh"])
    world = transform_points(mats[node_i], pos)
    rings = {k: [] for k in range(193)}
    for i, (u, v) in enumerate(uv):
        if v < 1.0:
            rings[int(round(float(u) * 192))].append(i)
    centers = []
    radii = []
    for k in range(193):
        pts = world[rings[k]]
        c = pts.mean(axis=0)
        centers.append(c)
        radii.append(float(np.linalg.norm(pts - c, axis=1).mean()))
    # Drop the duplicated closing ring.
    centers = np.array(centers[:-1])
    radii = radii[:-1]
    return centers, radii, world


def extract_eyes(gltf, blob, mats):
    eyes = {}
    for name in ("Eye_L", "Eye_R"):
        node_i = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == name)
        pos, _, _ = mesh_arrays(gltf, blob, gltf["nodes"][node_i]["mesh"])
        world = transform_points(mats[node_i], pos)
        eyes[name] = {
            "center": world.mean(axis=0).tolist(),
            "radii": ((world.max(axis=0) - world.min(axis=0)) * 0.5).tolist(),
        }
    return eyes


def extract_tail(gltf, blob, mats):
    wisps = []
    samples = []
    for w in range(1, 6):
        name = f"Tail_Wisp_{w}"
        node_i = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == name)
        pos, uv, _ = mesh_arrays(gltf, blob, gltf["nodes"][node_i]["mesh"])
        world = transform_points(mats[node_i], pos)
        wisps.append(world)
        if uv is None:
            continue
        # Sample a centerline by UV.v bands.
        bands = np.linspace(0.0, 1.0, 18)
        line = []
        for v in bands:
            mask = np.abs(uv[:, 1] - v) < 0.04
            if mask.sum() < 3:
                continue
            line.append(world[mask].mean(axis=0))
        if line:
            samples.append(np.array(line))
    all_pts = np.vstack(wisps)
    # Height-binned centroid gives a stable printable tail spine.
    ys = np.linspace(all_pts[:, 1].max(), all_pts[:, 1].min(), 22)
    spine = []
    for i, y in enumerate(ys):
        band = 0.08 if i not in (0, len(ys) - 1) else 0.12
        mask = np.abs(all_pts[:, 1] - y) <= band
        if mask.sum() < 4:
            continue
        spine.append(all_pts[mask].mean(axis=0))
    return {
        "spine": np.array(spine).tolist(),
        "bbox_min": all_pts.min(axis=0).tolist(),
        "bbox_max": all_pts.max(axis=0).tolist(),
        "wisp_samples": [s.tolist() for s in samples],
    }


def extract_silver(gltf, blob, mats):
    flows = []
    for name in ("Silver_Flow_1", "Silver_Flow_2", "Silver_Flow_3"):
        node_i = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == name)
        pos, uv, _ = mesh_arrays(gltf, blob, gltf["nodes"][node_i]["mesh"])
        world = transform_points(mats[node_i], pos)
        if uv is None:
            continue
        rings = []
        for k in range(0, 192, 4):
            mask = np.abs(uv[:, 0] * 192 - k) < 0.6
            if mask.sum() >= 3:
                rings.append(world[mask].mean(axis=0).tolist())
        flows.append({"name": name, "centerline": rings})
    return flows


def projected_triangles(world, indices):
    tris = []
    if indices is None:
        indices = np.arange(len(world), dtype=np.int32)
    for a, b, c in indices.reshape(-1, 3):
        tri = world[[a, b, c]][:, :2]
        tris.append(tri.tolist())
    return tris


def extract_glyphs(path: Path):
    gltf, blob = read_glb(path)
    mats = world_matrices(gltf)
    tracks = animation_tracks(gltf, blob)
    marks = []
    for i, node in enumerate(gltf["nodes"]):
        name = node.get("name") or ""
        if not name.startswith("RT_Glyph_"):
            continue
        # Glyph Idle drifts marks off the loop after the assembled pose.
        # t=0 / t=6 is the readable Glyph form; keep each mark's peak scale so
        # staggered reveals still print as a complete set of etched marks.
        time = 0.0
        translation, rotation, scale = node_trs_at(node, tracks, time)
        scale_track = tracks.get(name, {}).get("scale")
        peak = float(np.max(scale_track["v"][:, 0])) if scale_track is not None else float(np.mean(scale))
        scale = np.array([peak, peak, peak], dtype=np.float64)
        parent = parent_world_without_node(gltf, mats, i)
        world_m = parent @ trs_matrix(translation, rotation, scale)
        pos, _, idx = mesh_arrays(gltf, blob, node["mesh"])
        world = transform_points(world_m, pos)
        marks.append(
            {
                "name": name,
                "mesh": gltf["meshes"][node["mesh"]].get("name"),
                "time": time,
                "center": world.mean(axis=0).tolist(),
                "scale": float(np.mean(scale)),
                "peak_scale": peak,
                "triangles_xy": projected_triangles(world, idx),
            }
        )
    return marks


def extract_cubes(path: Path):
    gltf, blob = read_glb(path)
    mats = world_matrices(gltf)
    tracks = animation_tracks(gltf, blob)
    cubes = []
    for i, node in enumerate(gltf["nodes"]):
        name = node.get("name") or ""
        if not name.startswith("Compile_Cube_"):
            continue
        # Use the authored assembled pose at t=0.
        translation, rotation, scale = node_trs_at(node, tracks, 0.0)
        parent = parent_world_without_node(gltf, mats, i)
        world_m = parent @ trs_matrix(translation, rotation, scale)
        pos, _, idx = mesh_arrays(gltf, blob, node["mesh"])
        world = transform_points(world_m, pos)
        cubes.append(
            {
                "name": name,
                "center": world.mean(axis=0).tolist(),
                "scale": np.array(scale).tolist(),
                "corners_xy": world[:, :2].tolist(),
                "bbox_min": world.min(axis=0).tolist(),
                "bbox_max": world.max(axis=0).tolist(),
            }
        )
    return cubes


def curve_centerline(world, uv, step=4):
    if uv is None:
        return world[:: max(1, len(world) // 24)].tolist()
    rings = []
    umax = float(uv[:, 0].max()) or 1.0
    count = max(8, int(round(umax * 48)))
    for k in range(0, count, step):
        u = k / max(count - 1, 1)
        mask = np.abs(uv[:, 0] - u) < 0.03
        if mask.sum() >= 3:
            rings.append(world[mask].mean(axis=0).tolist())
    return rings or world[:: max(1, len(world) // 24)].tolist()


def extract_surge(path: Path):
    gltf, blob = read_glb(path)
    mats = world_matrices(gltf)
    details = {"arcs": [], "filaments": [], "veins": [], "sparks": []}
    for i, node in enumerate(gltf["nodes"]):
        name = node.get("name") or ""
        if node.get("mesh") is None:
            continue
        pos, uv, _ = mesh_arrays(gltf, blob, node["mesh"])
        world = transform_points(mats[i], pos)
        if name.startswith("Surge_Arc_"):
            details["arcs"].append({"name": name, "centerline": curve_centerline(world, uv, 2)})
        elif name.startswith("Surge_Filament_"):
            details["filaments"].append(
                {"name": name, "centerline": curve_centerline(world, uv, 2)}
            )
        elif name.startswith("Surge_Plasma_Vein_"):
            details["veins"].append({"name": name, "centerline": curve_centerline(world, uv, 3)})
        elif name.startswith("Surge_Spark_"):
            details["sparks"].append(
                {
                    "name": name,
                    "center": world.mean(axis=0).tolist(),
                    "radius": float(np.linalg.norm(world - world.mean(axis=0), axis=1).mean()),
                }
            )
    return details


def find_source(explicit: Path | None) -> Path:
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(
        [
            Path("/tmp/mrdj-dev-suite/apps/i2-companion/assets/infie"),
            Path("/tmp/companion/assets/infie"),
            ROOT / "vendor" / "infie-glb",
        ]
    )
    for path in candidates:
        if (path / "infie-mist.glb").exists():
            return path
    raise SystemExit(
        "Could not find Infie GLBs. Pass --source pointing at the companion assets/infie folder."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    source = find_source(args.source)
    args.out.mkdir(parents=True, exist_ok=True)

    mist_gltf, mist_blob = read_glb(source / "infie-mist.glb")
    mist_mats = world_matrices(mist_gltf)
    centers, radii, core_world = extract_centerline(mist_gltf, mist_blob, mist_mats)
    payload = {
        "source": {
            "mist": "infie-mist.glb",
            "glyph": "infie_glyph_realtime.glb",
            "surge": "infie_surge_realtime.glb",
            "compile": "infie_compile_realtime.glb",
            "notes": "World-space rest pose extracted from the companion GLB exports. Glyph marks are sampled at each mark's peak Idle scale so the printable relief shows the fully revealed Glyph form.",
        },
        "core": {
            "centerline": centers.tolist(),
            "radii": radii,
            "mean_radius": float(np.mean(radii)),
            "bbox_min": core_world.min(axis=0).tolist(),
            "bbox_max": core_world.max(axis=0).tolist(),
        },
        "eyes": extract_eyes(mist_gltf, mist_blob, mist_mats),
        "tail": extract_tail(mist_gltf, mist_blob, mist_mats),
        "silver_flow": extract_silver(mist_gltf, mist_blob, mist_mats),
        "glyph": extract_glyphs(source / "infie_glyph_realtime.glb"),
        "compile": extract_cubes(source / "infie_compile_realtime.glb"),
        "surge": extract_surge(source / "infie_surge_realtime.glb"),
        "palette": {
            "Mist": {"rgb": [0.16, 0.83, 0.76], "print": "teal"},
            "Glyph": {"rgb": [0.34, 0.94, 0.82], "print": "mint"},
            "Surge": {"rgb": [0.47, 0.93, 1.00], "print": "ice-cyan"},
            "Compile": {"rgb": [0.13, 0.92, 0.85], "print": "aqua"},
        },
    }
    out = args.out / "infie-geometry.json"
    out.write_text(json.dumps(payload))
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    print(
        f"centerline {len(centers)} rings, glyphs {len(payload['glyph'])}, "
        f"cubes {len(payload['compile'])}, sparks {len(payload['surge']['sparks'])}"
    )


if __name__ == "__main__":
    main()
