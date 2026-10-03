"""Last tier of the asset router: when no source has the asset and ``PROSPER_ASSET_GEN=1``, make it with a local model.

Never raises and never blocks a build for long: it returns None when generation is off, a model is missing or refused by the
licence policy, or anything goes wrong, and the router falls back exactly as it did before.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Optional

from conductor.asset_fetcher.asset_result import AssetResult

SPRITE_TYPES = ("sprite", "2d", "image", "icon", "portrait", "character", "ui", "background")
MODEL_TYPES = ("model", "3d", "3d model", "3d_model")


def enabled() -> bool:
    return os.getenv("PROSPER_ASSET_GEN", "").strip().lower() in ("1", "true", "yes", "on")


def out_dir() -> Path:
    return Path(os.getenv("PROSPER_GENERATED_ASSETS_DIR") or Path(__file__).resolve().parents[2] / "data" / "generated_assets")


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:48] or "asset"


def route(entity_id: str, keywords: List, asset_type: str) -> Optional[AssetResult]:
    if not enabled():
        return None
    kind = (asset_type or "").lower()
    prompt = " ".join(k if isinstance(k, str) else " ".join(k) for k in (keywords or [])[:3]).strip() or entity_id.replace("_", " ")
    name = _slug(entity_id)
    base = out_dir() / name
    try:
        from conductor import asset_gen
        if kind in MODEL_TYPES:
            r = asset_gen.generate_mesh(prompt, base, name)
            path, pack = r["path"], "Generated: " + r["mesh_backend"]
        elif kind in SPRITE_TYPES or kind not in ("sfx", "music", "sound", "audio", "material", "texture_pbr"):
            r = asset_gen.generate_sprite(prompt, base, name)
            path, pack = r["path"], "Generated: " + r["backend"]
        else:
            return None
        print(f"[asset_gen] {entity_id}: generated {Path(path).name} ({pack})")
        return AssetResult(entity_id=entity_id, file_path=Path(path), license="generated", attribution="", source_url="local-generation",
                           pack_name=pack, tier_used=4)
    except Exception as e:                                       # refused, not installed, bad picture, out of memory: the router moves on
        print(f"[asset_gen] {entity_id}: not generated ({type(e).__name__}: {str(e)[:160]})")
        return None
