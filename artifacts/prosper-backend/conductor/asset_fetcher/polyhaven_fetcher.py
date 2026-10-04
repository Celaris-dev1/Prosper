"""Poly Haven 3D models (every asset on the site is CC0).

Search the public catalogue by keyword, then download the glTF with its .bin and textures at a
small resolution, so the result loads in three.js and Godot without conversion. Real-world props
(furniture, rocks, plants, crates, barrels); not stylised characters or sci-fi hulls.
"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from .asset_cache import AssetCache
from .asset_result import AssetResult

API = "https://api.polyhaven.com"
HEADERS = {"User-Agent": "Prosper/1.0 asset router"}
DOWNLOAD_DIR = Path("assets/downloaded")
RESOLUTIONS = ("1k", "2k", "4k")
MAX_BYTES = 25 * 1024 * 1024
_CATALOGUE: Dict[str, Any] = {"at": 0.0, "data": {}}


def _catalogue() -> Dict[str, Any]:
    if _CATALOGUE["data"] and time.time() - _CATALOGUE["at"] < 3600:
        return _CATALOGUE["data"]
    r = requests.get(f"{API}/assets", params={"t": "models"}, headers=HEADERS, timeout=30)
    r.raise_for_status()
    _CATALOGUE.update(at=time.time(), data=r.json())
    return _CATALOGUE["data"]


def _tokens(words: List[str]) -> set:
    return {w for k in words for w in re.sub(r"[_\-]+", " ", str(k).lower()).split() if len(w) > 2}


# Words that name a role, not an object: "player" matched a cassette *player*, "system" a sound system.
_GENERIC = {"player", "enemy", "hint", "model", "object", "item", "thing", "star", "system", "world", "level", "main", "game", "hero"}


def search(keywords: List[str], limit: int = 5) -> List[str]:
    """Asset ids ranked by keyword overlap with name, tags and categories. A candidate must carry a specific wanted word in its NAME
    (a tag alone is not enough), so a model is never chosen only because of a role word like "player"."""
    want = _tokens(keywords) - _GENERIC
    if not want:
        return []
    scored = []
    for aid, info in _catalogue().items():
        bag = _tokens([info.get("name", ""), aid] + list(info.get("tags", [])) + list(info.get("categories", [])))
        name_bag = _tokens([info.get("name", ""), aid])
        score = 3 * len(want & name_bag) + len(want & bag)
        if score and want & name_bag:
            scored.append((score, aid))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [a for _, a in scored[:limit]]


def _download(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, headers=HEADERS, timeout=60, stream=True) as r:
        if r.status_code != 200:
            return False
        size = 0
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                size += len(chunk)
                if size > MAX_BYTES:
                    return False
                f.write(chunk)
    return True


def fetch_polyhaven_model(entity_id: str, keywords: List[str], asset_type: str = "model") -> Optional[AssetResult]:
    cache = AssetCache()
    cached = cache.get(entity_id, f"{API}/polyhaven")
    if cached and Path(cached.file_path).is_file():
        return cached
    try:
        ids = search(keywords)
    except Exception as e:
        print(f"[polyhaven] catalogue failed: {e}")
        return None
    for aid in ids:
        try:
            files = requests.get(f"{API}/files/{aid}", headers=HEADERS, timeout=30).json().get("gltf", {})
        except Exception:
            continue
        res = next((r for r in RESOLUTIONS if r in files), None)
        if not res:
            continue
        entry = files[res]["gltf"]
        out = DOWNLOAD_DIR / entity_id / aid
        main = out / Path(entry["url"]).name
        ok = _download(entry["url"], main)
        for rel, meta in files[res]["gltf"].get("include", {}).items():
            ok = ok and _download(meta["url"], out / rel)
        if not ok:
            continue
        result = AssetResult(entity_id=entity_id, file_path=main.resolve(), license="CC0", attribution="",
                             source_url=f"https://polyhaven.com/a/{aid}",
                             pack_name=f"Poly Haven: {aid}", tier_used=4)
        cache.set(result)
        return result
    return None
