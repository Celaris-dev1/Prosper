#!/usr/bin/env python3
"""Make a game-ready .glb from a text prompt (or a concept image) with open models on Hugging Face Spaces.

  python scripts/assets/img2model.py out.glb --prompt "a fox adventurer with a green scarf"  [--style "..."]
  python scripts/assets/img2model.py out.glb --image concept.png

Pipeline: FLUX.1-schnell draws a concept on a plain white background (a busy background gets modelled as a slab
behind the object), then TRELLIS turns it into a textured mesh (~20k triangles, 1024 texture). Hunyuan3D-2 is the
fallback (its texture stage was broken upstream on 2026-11-15). Needs HF_TOKEN in the environment: the anonymous
ZeroGPU allowance is about one run a day. The output gets vertex normals (TRELLIS meshes have none) and a
non-metallic material, so it lights correctly in three.js.
"""
from __future__ import annotations

import argparse
import os
import shutil
import tempfile
import time
from pathlib import Path

STYLE = ("stylized hand-painted 3D game asset, chunky readable shapes, soft warm colors, single object, isolated on a "
         "pure plain white background, no ground, no shadow, front three-quarter view")


def _client(space: str, timeout: float = 700):
    import httpx
    from gradio_client import Client
    tok = os.getenv("HF_TOKEN") or None
    kw = {"httpx_kwargs": {"timeout": httpx.Timeout(timeout)}}
    return Client(space, token=tok, **kw) if tok else Client(space, **kw)


def concept(prompt: str, out: Path, style: str = STYLE, seed: int = 11) -> Path:
    from PIL import Image
    img = _client("black-forest-labs/FLUX.1-schnell").predict(f"{prompt}, {style}", seed, False, 1024, 1024, 4, api_name="/infer")[0]
    Image.open(img).convert("RGB").save(out)
    return out


def _path(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        x = v.get("value", v.get("path"))
        return x if isinstance(x, str) else (x or {}).get("path")
    return None


def trellis(image: Path) -> Path:
    from gradio_client import handle_file
    c = _client("trellis-community/TRELLIS")
    c.predict(api_name="/start_session")
    r = c.predict(handle_file(str(image)), [], 0, 7.5, 12, 3.0, 12, "stochastic", 0.95, 1024, api_name="/generate_and_extract_glb")
    return Path(_path(r[2]) or _path(r[1]))


def hunyuan(image: Path) -> Path:
    from gradio_client import handle_file
    t0 = time.time()
    try:
        _client("tencent/Hunyuan3D-2").predict(None, handle_file(str(image)), None, None, None, None, 30, 5.0, 1234, 256,
                                               True, 8000, False, api_name="/generation_all")
    except Exception:
        pass                         # files may have downloaded before the reply failed
    found = [p for p in (Path(tempfile.gettempdir()) / "gradio").rglob("*.glb") if p.stat().st_mtime >= t0 - 1]
    if not found:
        raise RuntimeError("hunyuan: no model")
    return max(found, key=lambda p: p.stat().st_mtime)


def finish(src: Path, dst: Path) -> None:
    """Add normals and a non-metallic material (trimesh keeps the texture)."""
    import trimesh
    scene = trimesh.load(src, force="scene")
    for g in scene.geometry.values():
        if isinstance(g, trimesh.Trimesh):
            _ = g.vertex_normals                      # computed and exported
            m = getattr(g.visual, "material", None)
            if m is not None and hasattr(m, "metallicFactor"):
                m.metallicFactor, m.roughnessFactor = 0.0, 0.8
    scene.export(dst)


def make(out: Path, prompt: str = "", image: Path | None = None, style: str = STYLE) -> Path:
    out = Path(out)
    if image is None:
        image = concept(prompt, out.with_suffix(".png"), style)
    raw = None
    for fn in (trellis, hunyuan):
        try:
            raw = fn(Path(image))
            break
        except Exception as e:
            print(f"[img2model] {fn.__name__}: {str(e)[:160]}")
    if raw is None:
        raise RuntimeError("no generator answered")
    shutil.copy(raw, out.with_suffix(".raw.glb"))
    try:
        finish(out.with_suffix(".raw.glb"), out)
    except Exception as e:
        print(f"[img2model] finish skipped: {e}")
        shutil.copy(raw, out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--image")
    ap.add_argument("--style", default=STYLE)
    a = ap.parse_args()
    print(make(Path(a.out), a.prompt, Path(a.image) if a.image else None, a.style))
