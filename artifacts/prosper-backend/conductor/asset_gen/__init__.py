"""Generate game assets with local models, under the licence policy, with provenance.

    from conductor.asset_gen import generate_image, generate_mesh
    generate_mesh("a wooden barrel with metal bands", manifest_dir, "barrel")   # image -> mesh -> assets3d/barrel.glb + a licences record

Only backends whose model licence passes the policy can run (``registry.usable``). Every output gets a record in the pack's
``licenses.json`` (model, repo, revision, prompt, seed, hashes), so the licensing engine covers it like a downloaded asset.
CLI: ``python -m conductor.asset_gen --help``.
"""
from __future__ import annotations

import importlib
import time
from pathlib import Path
from typing import Any, Dict, Optional

from conductor.asset_gen import provenance, registry

PLAIN = "pure white seamless background, no floor, no shadow, centered, single object, soft even lighting, game asset"
# For meshes the picture is cut out and rebuilt by TripoSR, so the object must stand out from the backdrop: a pale object (white robot, white
# crate) on a white backdrop was keyed away and the model came out as torn slabs. A flat saturated backdrop no object is likely to share keeps it whole.
MESH_BACKDROP = "solid flat magenta background, no floor, no shadow, centered, single object, soft even lighting, 3d render, game asset"


class Refused(RuntimeError):
    """The backend is not allowed by the licence policy, or is not installed."""


def _backend(name: str, kind: str, policy: str) -> Dict[str, Any]:
    b = registry.BACKENDS.get(name)
    if not b or b["kind"] != kind:
        raise Refused(f"{name!r} is not a {kind} backend")
    u = registry.usable(name, policy)
    if not u["ok"]:
        raise Refused(f"{name} refused by the {policy} policy: {u['reason']}")
    a = registry.available(name)
    if not a["ok"]:
        raise Refused(f"{name} needs Python packages that are not installed: {', '.join(a['missing'])}")
    return {**b, "warnings": u["warnings"], "policy": policy}


def generate_image(prompt: str, manifest_dir: Path, name: str, *, backend: Optional[str] = None, subdir: str = "images", seed: int = 1,
                   size: int = 512, policy: str = "commercial", plain: bool = True) -> Dict[str, Any]:
    """Prompt -> <manifest_dir>/<subdir>/<name>.png plus a licence record. ``plain`` appends a plain-background suffix."""
    chosen = backend or registry.choose("image", policy)
    if not chosen:
        raise Refused("no policy-approved image backend is installed")
    b = _backend(chosen, "image", policy)
    mod = importlib.import_module(f"conductor.asset_gen.backends.{b['module']}")
    out = Path(manifest_dir) / subdir / f"{name}.png"
    full = f"{PLAIN}, {prompt}" if plain else prompt
    t = time.time()
    params = mod.generate(b, full, out, seed=seed, size=size)
    secs = round(time.time() - t, 1)
    rec = provenance.record([f"{name}.png"], chosen, b, full, seed, params, {f"{name}.png": out}, revision=mod.revision_of(b["repo"]))
    provenance.append(manifest_dir, subdir, rec)
    return {"path": str(out), "backend": chosen, "seconds": secs, "params": params, "record": rec}


def generate_mesh(prompt: str, manifest_dir: Path, name: str, *, image_backend: Optional[str] = None, mesh_backend: Optional[str] = None,
                  subdir: str = "assets3d", seed: int = 1, policy: str = "commercial", from_image: Optional[Path] = None,
                  resolution: int = 160, max_faces: int = 20000) -> Dict[str, Any]:
    """Prompt (or an existing picture) -> <manifest_dir>/<subdir>/<name>.glb, with records for the picture and the mesh."""
    mb = mesh_backend or registry.choose("mesh", policy)
    if not mb:
        raise Refused("no policy-approved mesh backend is installed")
    mbk = _backend(mb, "mesh", policy)
    t0 = time.time()
    if from_image:
        image_path, img_res = Path(from_image), None
    else:
        img_res = generate_image(f"{MESH_BACKDROP}, {prompt}", manifest_dir, name + "_source", backend=image_backend, subdir="generated_sources", seed=seed,
                                 policy=policy, plain=False)
        image_path = Path(img_res["path"])
    mod = importlib.import_module(f"conductor.asset_gen.backends.{mbk['module']}")
    out = Path(manifest_dir) / subdir / f"{name}.glb"
    params = mod.generate(mbk, image_path, out, resolution=resolution, max_faces=max_faces)
    rec = provenance.record([f"{name}.glb"], mb, mbk, prompt, seed, {**params, "source_image": image_path.name}, {f"{name}.glb": out, image_path.name: image_path})
    provenance.append(manifest_dir, subdir, rec)
    return {"path": str(out), "mesh_backend": mb, "image": img_res and img_res["path"], "seconds": round(time.time() - t0, 1), "params": params, "record": rec}


def generate_sprite(prompt: str, manifest_dir: Path, name: str, *, backend: Optional[str] = None, subdir: str = "images", seed: int = 1,
                    size: int = 512, policy: str = "commercial", max_side: Optional[int] = None) -> Dict[str, Any]:
    """Prompt -> a transparent PNG cut out from a plain background (portraits, props, icons), with a licence record.
    ``max_side`` shrinks the result (a 960x540 game needs a 360px portrait, not 512px). The raw picture is not kept; its hash is."""
    import tempfile
    chosen = backend or registry.choose("image", policy)
    if not chosen:
        raise Refused("no policy-approved image backend is installed")
    b = _backend(chosen, "image", policy)
    mod = importlib.import_module(f"conductor.asset_gen.backends.{b['module']}")
    full = f"{PLAIN}, {prompt}"                      # the background instruction first: a long prompt makes the model draw a scene behind the subject
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / f"{name}_raw.png"
        params = mod.generate(b, full, raw, seed=seed, size=size)
        from PIL import Image
        from conductor.asset_gen.backends.mesh_triposr import cut_out
        rgba, coverage = cut_out(Image.open(raw))
        box = rgba.split()[3].getbbox()
        if box:
            rgba = rgba.crop(box)
        if max_side and max(rgba.size) > max_side:
            rgba.thumbnail((max_side, max_side), Image.LANCZOS)
        out = Path(manifest_dir) / subdir / f"{name}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        rgba.save(out, optimize=True)
        rec = provenance.record([f"{name}.png"], chosen, b, full, seed, {**params, "cutout_coverage": round(coverage, 3), "max_side": max_side},
                                {f"{name}.png": out, raw.name: raw}, revision=mod.revision_of(b["repo"]))
    provenance.append(manifest_dir, subdir, rec)
    return {"path": str(out), "backend": chosen, "size": list(rgba.size), "coverage": round(coverage, 3), "record": rec}
