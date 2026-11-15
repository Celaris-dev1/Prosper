#!/usr/bin/env python3
"""Turn one concept image into a game-ready .glb with an open image-to-3D model on a Hugging Face Space.

  python scripts/assets/img2model.py concept.png out.glb [--faces 20000] [--space tencent/Hunyuan3D-2]

Uses HF_TOKEN from the environment when set (needed for more than about one generation a day; anonymous ZeroGPU
quota is shared per IP across every ZeroGPU Space). One call to Hunyuan3D-2 /generation_all at default settings
(30 steps; fewer gives noise, see Docs/AA-LOOP.md 22:14 tick). Whatever the reply looks like, the newest .glb the
client downloaded is kept, so a parsing slip never wastes the day's quota. The mesh is then decimated to --faces
triangles (trimesh + fast-simplification) and normals recomputed.
"""
from __future__ import annotations

import argparse
import os
import shutil
import tempfile
import time
from pathlib import Path


def generate(image: Path, space: str) -> Path:
    from gradio_client import Client, handle_file
    t0 = time.time()
    tok = os.getenv("HF_TOKEN") or None
    c = Client(space, token=tok) if tok else Client(space)   # newer gradio_client: token=, older: hf_token=
    err = None
    try:
        c.predict(None, handle_file(str(image)), None, None, None, None, 30, 5.0, 1234, 256, True, 8000, False,
                  api_name="/generation_all")
    except Exception as e:          # keep going: the files may have downloaded before the reply failed to parse
        err = e
    roots = [Path(tempfile.gettempdir()) / "gradio", Path(os.getenv("GRADIO_TEMP_DIR", "/nonexistent"))]
    found = [p for r in roots if r.is_dir() for p in r.rglob("*.glb") if p.stat().st_mtime >= t0 - 1]
    if not found:
        raise RuntimeError(f"no model downloaded ({err})")
    textured = [p for p in found if "white" not in p.name]
    return max(textured or found, key=lambda p: p.stat().st_mtime)


def decimate(src: Path, dst: Path, faces: int) -> int:
    import trimesh
    scene = trimesh.load(src, force="scene")
    for name, g in list(scene.geometry.items()):
        if isinstance(g, trimesh.Trimesh) and len(g.faces) > faces:
            try:
                g2 = g.simplify_quadric_decimation(face_count=faces)
            except TypeError:
                g2 = g.simplify_quadric_decimation(faces)
            if hasattr(g, "visual") and getattr(g.visual, "kind", None) == "texture":
                g2.visual = g.visual   # fast-simplification drops UVs on some versions; keep the material at least
            scene.geometry[name] = g2
    for g in scene.geometry.values():
        if isinstance(g, trimesh.Trimesh):
            g.fix_normals()
    scene.export(dst)
    return sum(len(g.faces) for g in scene.geometry.values() if isinstance(g, trimesh.Trimesh))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("out")
    ap.add_argument("--faces", type=int, default=20000)
    ap.add_argument("--space", default="tencent/Hunyuan3D-2")
    a = ap.parse_args()
    raw = generate(Path(a.image), a.space)
    keep = Path(a.out).with_suffix(".raw.glb")
    shutil.copy(raw, keep)
    print("raw", keep, "->", a.out, decimate(keep, Path(a.out), a.faces), "faces")
