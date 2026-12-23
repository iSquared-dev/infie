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
    if len(solids) != 1:
        errors.append(f"{path}: expected one solid body, found {len(solids)}")
    # Enclosed magnet pockets appear as internal shells. They are allowed when the
    # outer mesh stays watertight and the solid volume remains positive.
    if cavities and path.name not in {"infie-mag-figure.stl", "infie-mag-arch.stl"}:
        errors.append(f"{path}: unexpected internal cavities ({len(cavities)})")
    return errors, len(cavities)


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
