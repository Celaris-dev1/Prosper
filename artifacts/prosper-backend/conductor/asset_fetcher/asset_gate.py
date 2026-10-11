"""Gate for 3D model assets: does the file load, is the scale sane, does it have geometry.

Reads the glTF/GLB JSON directly (no engine needed), so it runs at build time. Returns findings the
build can act on instead of discovering a 4000-unit or empty model during play.
"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path
from typing import Any, Dict, List

MAX_FILE_MB = 25
SCALE_MIN, SCALE_MAX = 0.01, 500.0  # bounding-box largest side, in model units (metres)


def _read_gltf(path: Path) -> Dict[str, Any]:
    if path.suffix.lower() == ".glb":
        data = path.read_bytes()
        if data[:4] != b"glTF":
            raise ValueError("not a GLB (bad magic)")
        # header: magic(4) version(4) length(4) | chunk0: length(4) type(4)=="JSON" data(length)
        length = struct.unpack_from("<I", data, 12)[0]
        if data[16:20] != b"JSON":
            raise ValueError("first GLB chunk is not JSON")
        return json.loads(data[20:20 + length].decode("utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))


def inspect_model(path: Path) -> Dict[str, Any]:
    """{ok, problems, size, animations, meshes, triangles, bytes} for a .gltf or .glb."""
    path = Path(path)
    info: Dict[str, Any] = {"path": str(path), "problems": [], "bytes": 0}
    if not path.is_file():
        info["problems"].append("file missing")
        return info
    info["bytes"] = path.stat().st_size
    if info["bytes"] > MAX_FILE_MB * 1024 * 1024:
        info["problems"].append(f"file is {info['bytes'] // (1024 * 1024)} MB (limit {MAX_FILE_MB})")
    try:
        g = _read_gltf(path)
    except Exception as e:
        info["problems"].append(f"does not parse: {e}")
        return info
    acc = g.get("accessors", [])
    lo, hi, tris = [1e18] * 3, [-1e18] * 3, 0
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            p = prim.get("attributes", {}).get("POSITION")
            if p is not None and p < len(acc) and acc[p].get("min") and acc[p].get("max"):
                lo = [min(a, b) for a, b in zip(lo, acc[p]["min"])]
                hi = [max(a, b) for a, b in zip(hi, acc[p]["max"])]
            i = prim.get("indices")
            n = acc[i]["count"] if i is not None and i < len(acc) else (acc[p]["count"] if p is not None and p < len(acc) else 0)
            tris += n // 3
    info.update(meshes=len(g.get("meshes", [])), triangles=tris, animations=[a.get("name", "") for a in g.get("animations", [])])
    for buf in g.get("buffers", []):
        uri = buf.get("uri", "")
        if uri and not uri.startswith("data:") and not (path.parent / uri).is_file():
            info["problems"].append(f"buffer {uri} missing next to the model")
    for img in g.get("images", []):
        uri = img.get("uri", "")
        if uri and not uri.startswith("data:") and not (path.parent / uri).is_file():
            info["problems"].append(f"texture {uri} missing next to the model")
    if not tris:
        info["problems"].append("no geometry")
    elif hi[0] >= lo[0]:
        info["size"] = [round(h - l, 3) for h, l in zip(hi, lo)]
        biggest = max(info["size"])
        if biggest < SCALE_MIN or biggest > SCALE_MAX:
            info["problems"].append(f"largest side is {biggest} units (expected {SCALE_MIN}-{SCALE_MAX}); needs a scale")
    return info


def check_assets(paths: List[Path]) -> List[Dict[str, Any]]:
    """Inspect each model; returns only the ones with problems."""
    return [r for r in (inspect_model(p) for p in paths) if r["problems"]]


# Generated meshes (image -> mesh) are lumpy at best; only a mesh that clears these checks may be used, otherwise the caller
# keeps the curated kit model. Triangle bounds reject empty and runaway output; the aspect check rejects slivers and slabs.
GEN_TRIS_MIN, GEN_TRIS_MAX, GEN_MIN_ASPECT = 150, 80_000, 0.04


def check_generated_mesh(path: Path) -> Dict[str, Any]:
    """{ok, problems, info}: ok means the mesh may be used as a background prop."""
    info = inspect_model(path)
    problems = list(info.get("problems", []))
    tris = info.get("triangles", 0)
    if tris and tris < GEN_TRIS_MIN:
        problems.append(f"only {tris} triangles (min {GEN_TRIS_MIN}): too coarse to read as an object")
    if tris > GEN_TRIS_MAX:
        problems.append(f"{tris} triangles (max {GEN_TRIS_MAX}): too heavy for a prop")
    size = info.get("size")
    if size and max(size) > 0 and min(size) / max(size) < GEN_MIN_ASPECT:
        problems.append(f"degenerate shape {size}: a sliver or a flat slab")
    return {"ok": not problems, "problems": problems, "info": info}


# 2D sprites: a keyword search returns whatever shares the word. A "ball" came back as a 3x3 sheet of glow orbs with a comet tail
# (drawn as one ball it looked like nine) and a "paddle" came back as a knight. Check the picture itself: a sheet has many separate
# shapes, and a role has a shape (a paddle is a wide bar, a ball is round).
_SHEET_MIN_BLOBS = 3
_ROUND_ROLES = re.compile(r"\b(ball|orb|coin|bullet|pellet|puck)\b")
_BAR_ROLES = re.compile(r"\b(paddle|bat|plank|bar|platform)\b")


def _blobs(path: Path):
    """Return (blob_count, bbox_w, bbox_h) of the opaque pixels, measured on a small copy."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    scale = 96 / max(im.size)
    if scale < 1:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))))
    a = im.getchannel("A")
    w, h = a.size
    px = a.load()
    on = [[px[x, y] > 40 for x in range(w)] for y in range(h)]
    seen = [[False] * w for _ in range(h)]
    sizes: List[int] = []
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if not on[y][x]:
                continue
            minx, miny, maxx, maxy = min(minx, x), min(miny, y), max(maxx, x), max(maxy, y)
            if seen[y][x]:
                continue
            n, stack = 0, [(x, y)]
            seen[y][x] = True
            while stack:
                cx, cy = stack.pop()
                n += 1
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and on[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            sizes.append(n)
    if not sizes:
        return 0, 0, 0
    # Specks smaller than a tenth of the biggest shape are noise, not separate sprites.
    big = [n for n in sizes if n >= max(sizes) * 0.1]
    return len(big), maxx - minx + 1, maxy - miny + 1


def inspect_sprite(path: Path, name: str = "") -> Dict[str, Any]:
    """Check one 2D image against what its name says it is. Returns {"path", "problems": [...]}."""
    info: Dict[str, Any] = {"path": str(path), "problems": []}
    role = re.sub(r"[_\-]+", " ", name.lower())
    try:
        count, bw, bh = _blobs(Path(path))
    except Exception as e:  # unreadable image
        info["problems"].append(f"image does not load: {e}")
        return info
    if count == 0:
        info["problems"].append("image is fully transparent")
        return info
    aspect = bw / max(1, bh)
    info.update(shapes=count, aspect=round(aspect, 2))
    if count >= _SHEET_MIN_BLOBS:
        info["problems"].append(f"{count} separate shapes: a sprite sheet, not a single sprite")
    if _BAR_ROLES.search(role) and aspect < 1.8:
        info["problems"].append(f"'{name}' should be a wide bar but the shape is {aspect:.2f}:1")
    if _ROUND_ROLES.search(role) and not 0.75 <= aspect <= 1.34:
        info["problems"].append(f"'{name}' should be round but the shape is {aspect:.2f}:1")
    return info
