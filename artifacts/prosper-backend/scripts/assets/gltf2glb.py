#!/usr/bin/env python3
"""Pack a .gltf with external .bin buffers and images into one self-contained .glb.

  python scripts/assets/gltf2glb.py in.gltf out.glb
"""
import json
import struct
import sys
from pathlib import Path


def pack(src: Path, dst: Path) -> None:
    g = json.loads(src.read_text(encoding="utf-8"))
    blob = bytearray()

    def add(data: bytes) -> int:
        while len(blob) % 4:
            blob.append(0)
        off = len(blob)
        blob.extend(data)
        return off

    offsets = []
    for b in g.get("buffers", []):
        offsets.append(add((src.parent / b["uri"]).read_bytes()))
    for v in g.get("bufferViews", []):
        v["byteOffset"] = v.get("byteOffset", 0) + offsets[v.get("buffer", 0)]
        v["buffer"] = 0
    for im in g.get("images", []):
        uri = im.pop("uri", None)
        if uri is None or uri.startswith("data:"):
            continue
        data = (src.parent / uri).read_bytes()
        g.setdefault("bufferViews", []).append({"buffer": 0, "byteOffset": add(data), "byteLength": len(data)})
        im["bufferView"] = len(g["bufferViews"]) - 1
        im.setdefault("mimeType", "image/png" if uri.lower().endswith(".png") else "image/jpeg")
    while len(blob) % 4:
        blob.append(0)
    g["buffers"] = [{"byteLength": len(blob)}]
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    dst.write_bytes(out)


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
