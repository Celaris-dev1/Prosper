#!/usr/bin/env python3
"""Remove the flat backdrop cards and ground discs that image-to-3D models add around an object.

  python scripts/assets/clean_cards.py in.glb out.glb

TRELLIS models what it sees in the concept image, including a glow halo or the ground under the object, as thin flat
pieces (a star came with a white card, trees with ground discs). The mesh is split into connected parts; a part
whose smallest extent is under 4% of its largest, and whose largest extent is over 35% of the object, is a card and
is dropped; specks under 30 faces go too. Needs trimesh, scipy and networkx.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


def clean(src: Path, dst: Path, thin: float = 0.04, big: float = 0.35) -> int:
    import trimesh
    scene = trimesh.load(src, force="scene")
    out = trimesh.Scene()
    dropped = 0
    for g in scene.geometry.values():
        if not isinstance(g, trimesh.Trimesh):
            continue
        h = float((g.bounds[1] - g.bounds[0]).max())
        for p in g.split(only_watertight=False):
            e = np.sort(p.bounds[1] - p.bounds[0])
            if len(p.faces) <= 30 or (e[0] < thin * e[2] and e[2] > big * h):
                dropped += 1
                continue
            out.add_geometry(p)
    if not out.geometry:
        raise ValueError("nothing left after cleaning")
    out.export(dst)
    return dropped


if __name__ == "__main__":
    print(clean(Path(sys.argv[1]), Path(sys.argv[2])), "parts dropped")
