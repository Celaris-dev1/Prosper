#!/usr/bin/env python3
"""Write a replacement model that occupies the same box as the model it replaces.

  python scripts/assets/swap_fit.py original.glb replacement.glb out.glb [--mode height|footprint|box]

Templates place model files with fixed scales (a level is laid out in the original model's units), so a model swapped
in from another pack must match the original's size and base position. The replacement's scene roots are wrapped in
one new node that scales (uniformly for height/footprint, per axis for box) and moves the model so its bounding box
sits where the original's does: same bottom, same centre in x/z. Bounds come from POSITION accessor min/max through
the node hierarchy (skinned characters use their bind pose).
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import List, Tuple

import numpy as np


def read_glb(p: Path) -> Tuple[dict, bytes]:
    b = p.read_bytes()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    rest = b[20 + jl:]
    blob = rest[8:8 + struct.unpack_from("<I", rest, 0)[0]] if rest else b""
    return g, blob


def write_glb(p: Path, g: dict, blob: bytes) -> None:
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    blob = blob + b"\0" * ((4 - len(blob) % 4) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob
    p.write_bytes(out)


def _local(n: dict) -> np.ndarray:
    if "matrix" in n:
        return np.array(n["matrix"], dtype=float).reshape(4, 4).T
    t = np.array(n.get("translation", [0, 0, 0]), dtype=float)
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    s = np.array(n.get("scale", [1, 1, 1]), dtype=float)
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def bounds(g: dict) -> Tuple[np.ndarray, np.ndarray]:
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    scene = g["scenes"][g.get("scene", 0)]

    def walk(i: int, parent: np.ndarray) -> None:
        nonlocal lo, hi
        n = g["nodes"][i]
        m = parent @ _local(n)
        if "mesh" in n:
            for prim in g["meshes"][n["mesh"]]["primitives"]:
                a = g["accessors"][prim["attributes"]["POSITION"]]
                if "min" not in a:
                    continue
                mn, mx = a["min"], a["max"]
                for c in np.array(np.meshgrid([mn[0], mx[0]], [mn[1], mx[1]], [mn[2], mx[2]])).T.reshape(-1, 3):
                    w = m @ np.array([*c, 1.0])
                    lo, hi = np.minimum(lo, w[:3]), np.maximum(hi, w[:3])
        for c in n.get("children", []):
            walk(c, m)

    for r in scene["nodes"]:
        walk(r, np.eye(4))
    return lo, hi


def fit(original: Path, replacement: Path, out: Path, mode: str = "height") -> List[float]:
    go, _ = read_glb(original)
    g, blob = read_glb(replacement)
    olo, ohi = bounds(go)
    rlo, rhi = bounds(g)
    osz, rsz = ohi - olo, np.maximum(rhi - rlo, 1e-6)
    if mode == "box":
        s = osz / rsz
    elif mode == "footprint":
        s = np.full(3, min(osz[0] / rsz[0], osz[2] / rsz[2]))
    else:
        s = np.full(3, osz[1] / rsz[1])
    oc, rc = (olo + ohi) / 2, (rlo + rhi) / 2
    t = [oc[0] - rc[0] * s[0], olo[1] - rlo[1] * s[1], oc[2] - rc[2] * s[2]]
    scene = g["scenes"][g.get("scene", 0)]
    g["nodes"].append({"name": "swap_fit", "children": list(scene["nodes"]), "scale": [float(v) for v in s], "translation": [float(v) for v in t]})
    scene["nodes"] = [len(g["nodes"]) - 1]
    write_glb(out, g, blob)
    return [float(v) for v in s]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("original")
    ap.add_argument("replacement")
    ap.add_argument("out")
    ap.add_argument("--mode", default="height", choices=["height", "footprint", "box"])
    a = ap.parse_args()
    print(fit(Path(a.original), Path(a.replacement), Path(a.out), a.mode))
