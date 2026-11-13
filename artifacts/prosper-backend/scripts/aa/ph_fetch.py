"""Download CC0 assets from Poly Haven (polyhaven.com, every asset CC0) into a folder a page can load.

    python scripts/aa/ph_fetch.py model fir_tree_01 DIR [--res 1k]    -> DIR/fir_tree_01/fir_tree_01.gltf (+ .bin, textures/)
    python scripts/aa/ph_fetch.py hdri kloofendal_48d_partly_cloudy_puresky DIR   -> DIR/<name>.hdr
    python scripts/aa/ph_fetch.py texture forrest_ground_01 DIR      -> DIR/<name>/{diff,nor,arm}.jpg
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

API = "https://api.polyhaven.com"
UA = {"User-Agent": "Prosper/1.0 (asset pipeline)"}


def _get(url: str) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def files(name: str) -> dict:
    return json.loads(_get(f"{API}/files/{name}"))


def model(name: str, out: Path, res: str = "1k") -> Path:
    d = files(name)["gltf"]
    res = res if res in d else sorted(d)[0]
    g = d[res]["gltf"]
    dst = out / name
    dst.mkdir(parents=True, exist_ok=True)
    main = dst / f"{name}.gltf"
    if not main.is_file():
        for rel, f in (g.get("include") or {}).items():
            p = dst / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.is_file():
                p.write_bytes(_get(f["url"]))
        main.write_bytes(_get(g["url"]))
    return main


def hdri(name: str, out: Path, res: str = "1k") -> Path:
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}.hdr"
    if not p.is_file():
        p.write_bytes(_get(files(name)["hdri"][res]["hdr"]["url"]))
    return p


def texture(name: str, out: Path, res: str = "1k") -> Path:
    d = files(name)
    dst = out / name
    dst.mkdir(parents=True, exist_ok=True)
    for key, short in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm")):
        if key in d and res in d[key]:
            f = d[key][res].get("jpg") or next(iter(d[key][res].values()))
            p = dst / f"{short}.jpg"
            if not p.is_file():
                p.write_bytes(_get(f["url"]))
    return dst


if __name__ == "__main__":
    kind, name, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1k"
    print({"model": model, "hdri": hdri, "texture": texture}[kind](name, out, res))
