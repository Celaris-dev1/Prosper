"""ambientCG PBR materials (every asset is CC0).

For floors, walls and other surfaces in 3D games. Downloads the 1K JPG set and keeps the colour,
normal and roughness maps; the result points at the colour map and its siblings sit next to it.
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import List, Optional

import requests

from .asset_cache import AssetCache
from .asset_result import AssetResult

API = "https://ambientcg.com/api/v2/full_json"
HEADERS = {"User-Agent": "Prosper/1.0 asset router"}
DOWNLOAD_DIR = Path("assets/downloaded")
_KEEP = re.compile(r"_(Color|NormalGL|Roughness|Metalness|AmbientOcclusion)\.(jpg|png)$", re.I)
MAX_ZIP = 40 * 1024 * 1024


def search(keywords: List[str], limit: int = 3) -> List[dict]:
    q = " ".join(re.sub(r"[_\-]+", " ", str(k)) for k in keywords).strip()
    if not q:
        return []
    r = requests.get(API, params={"type": "Material", "q": q, "limit": limit, "sort": "Popular",
                                  "include": "downloadData"}, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json().get("foundAssets", [])


def _one_k_zip(asset: dict) -> Optional[str]:
    cats = asset.get("downloadFolders", {}).get("default", {}).get("downloadFiletypeCategories", {})
    for d in cats.get("zip", {}).get("downloads", []):
        if d.get("attribute") == "1K-JPG" and d.get("size", 0) <= MAX_ZIP:
            return d.get("downloadLink") or d.get("fullDownloadPath")
    return None


def fetch_ambientcg_material(entity_id: str, keywords: List[str], asset_type: str = "material") -> Optional[AssetResult]:
    cache = AssetCache()
    cached = cache.get(entity_id, f"{API}/ambientcg")
    if cached and Path(cached.file_path).is_file():
        return cached
    found: List[dict] = []
    try:
        # The API needs every word to match: try the phrase, then each word alone.
        for q in [keywords] + [[w] for w in " ".join(map(str, keywords)).split()]:
            found = search(q)
            if found:
                break
    except Exception as e:
        print(f"[ambientcg] search failed: {e}")
        return None
    for asset in found:
        url = _one_k_zip(asset)
        if not url:
            continue
        try:
            resp = requests.get(url, headers=HEADERS, timeout=90)
            if resp.status_code != 200:
                continue
            out = DOWNLOAD_DIR / entity_id / asset["assetId"]
            out.mkdir(parents=True, exist_ok=True)
            colour = None
            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                for name in z.namelist():
                    if _KEEP.search(name):
                        (out / Path(name).name).write_bytes(z.read(name))
                        if re.search(r"_Color\.", name, re.I):
                            colour = out / Path(name).name
            if not colour:
                continue
        except Exception as e:
            print(f"[ambientcg] {asset.get('assetId')} failed: {e}")
            continue
        result = AssetResult(entity_id=entity_id, file_path=colour.resolve(), license="CC0", attribution="",
                             source_url=f"https://ambientcg.com/view?id={asset['assetId']}",
                             pack_name=f"ambientCG: {asset['assetId']}", tier_used=5)
        cache.set(result)
        return result
    return None
