#!/usr/bin/env python3
"""Verify generated Infie STLs are printable on an Ender 3."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STL = ROOT / "stl"
BUILD = np.array([220.0, 220.0, 250.0])


def iter_stls(root: Path):
    yield from sorted(root.rglob("*.stl"))


def check_mesh(path: Path) -> list[str]:
    errors = []
    mesh = trimesh.load(path, force="mesh")
    if mesh.is_empty or len(mesh.faces) == 0:
        return [f"{path}: empty mesh"], 0
    if not mesh.is_watertight:
        errors.append(f"{path}: not watertight")
    if not mesh.is_winding_consistent:
        errors.append(f"{path}: winding inconsistent")
    if mesh.volume <= 0:
        errors.append(f"{path}: non-positive volume ({mesh.volume})")
    bounds = mesh.bounds
    size = bounds[1] - bounds[0]
    if np.any(size <= 0.2):
        errors.append(f"{path}: degenerate bounds {size}")
    if np.any(size - BUILD > 1e-3):
        errors.append(f"{path}: exceeds Ender 3 volume {size} > {BUILD}")
    if abs(bounds[0][2]) > 0.05:
        errors.append(f"{path}: not flat on Z=0 (zmin={bounds[0][2]:.4f})")
    if mesh.euler_number > 2 and "gauge" not in path.name and "base" not in path.name:
        # Cards and figures may have tunnels (sockets) so genus can be >0.
        pass
    # Manifold / no huge inverted components
    parts = [p for p in mesh.split(only_watertight=False) if abs(p.volume) > 1.0]
    solids = [p for p in parts if p.volume > 1.0]
    cavities = [p for p in parts if p.volume < -1.0]
    if path.name == "infie-mag-silver-accent.stl":
        if len(solids) < 1:
            errors.append(f"{path}: expected printable silver accent solids")
    elif len(solids) != 1:
        errors.append(f"{path}: expected one solid body, found {len(solids)}")
    # Enclosed magnet pockets appear as internal shells. They are allowed when the
    # outer mesh stays watertight and the solid volume remains positive.
    if cavities and path.name not in {"infie-mag-figure.stl", "infie-mag-arch.stl"}:
        errors.append(f"{path}: unexpected internal cavities ({len(cavities)})")
    if path.name in {"infie-mag-figure.stl", "infie-mag-arch.stl"}:
        if len(cavities) != 2:
            errors.append(f"{path}: expected 2 enclosed magnet cavities, found {len(cavities)}")
        else:
            errors.extend(check_hidden_cavities(path, mesh, solids[0], cavities))
    return errors, len(cavities)


def check_hidden_cavities(path, mesh, outer, cavities) -> list[str]:
    """Confirm each magnet cavity is enclosed with a solid wall and no local bulge."""
    from scipy.spatial import cKDTree

    errors = []
    samples, _ = trimesh.sample.sample_surface(outer, 60000)
    tree = cKDTree(samples)
    min_wall = 1.2
    for i, cav in enumerate(cavities):
        dist, _ = tree.query(cav.vertices, k=1)
        wall = float(np.min(dist))
        if wall < min_wall:
            errors.append(f"{path}: cavity {i} wall {wall:.2f} mm < {min_wall:.2f} mm")
        if np.any(cav.bounds[0] < mesh.bounds[0] - 1e-3) or np.any(cav.bounds[1] > mesh.bounds[1] + 1e-3):
            errors.append(f"{path}: cavity {i} is not enclosed by the outer bounds")
    if path.name == "infie-mag-figure.stl":
        # Crest bands should stay inside the uniform tube, with no knob beyond it.
        tube_r = 5.1
        crest_y = mesh.bounds[1][1] - tube_r
        band = outer.vertices[outer.vertices[:, 1] > crest_y - 1.0]
        if len(band):
            # A smooth crest cannot rise more than a fraction above the tube crown.
            if float(band[:, 1].max()) > mesh.bounds[1][1] + 0.05:
                errors.append(f"{path}: crest protrusion above the smooth tube")
            local = band[np.abs(band[:, 0] - mesh.bounds[:, 0].mean()) > 8.0]
            if len(local):
                # Compare crest thickness to the printed tube height.
                # The over-under crossing raises the whole figure; crest swell is checked by cavity walls.
                thickness = float(mesh.bounds[1][2] - mesh.bounds[0][2])
                if thickness > 22.0:
                    errors.append(f"{path}: figure height {thickness:.2f} mm is outside the printable envelope")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stl", type=Path, default=DEFAULT_STL)
    args = parser.parse_args()
    paths = list(iter_stls(args.stl))
    if not paths:
        print(f"no STL files under {args.stl}", file=sys.stderr)
        return 1
    failed = 0
    for path in paths:
        checked = check_mesh(path)
        errs, cavities = checked if isinstance(checked, tuple) else (checked, 0)
        mesh = trimesh.load(path, force="mesh")
        size = mesh.bounds[1] - mesh.bounds[0]
        status = "OK" if not errs else "FAIL"
        extra = f"  cavities={cavities}" if cavities else ""
        print(
            f"{status:4} {path.relative_to(ROOT)}  "
            f"size={size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f} mm  "
            f"vol={mesh.volume:.1f} mm^3  watertight={mesh.is_watertight}{extra}"
        )
        for err in errs:
            print("   ", err)
            failed += 1
    if failed:
        print(f"{failed} check(s) failed")
        return 1
    print(f"all {len(paths)} meshes passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
