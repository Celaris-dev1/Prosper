"""3D models from the Kenney kits already cached for the three.js templates (conductor/asset_fetcher/kits3d.py).

Poly Haven holds scanned real-world props (a boombox, a cassette player, a Dutch galleon); a keyword search there turned a space
trader's "player ship" into a cassette player. A kit built for the genre has the right ships, cars, platforms and rocks, so the router
asks the kits first and only then Poly Haven. Matching is by file-name words after a small synonym step (ship -> craft, crate -> cargo).
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .asset_result import AssetResult

# genre word -> kits that carry its models, best first
GENRE_KITS: Dict[str, List[str]] = {
    "space": ["space-kit", "space-station-kit"], "trader": ["space-kit", "space-station-kit"], "galaxy": ["space-kit"],
    "racing": ["racing-kit", "car-kit"], "race": ["racing-kit", "car-kit"], "driving": ["car-kit", "racing-kit"],
    "platformer": ["platformer-kit", "nature-kit"], "arena": ["mini-arena", "mini-characters"],
    "shooter": ["mini-arena", "space-kit"], "dungeon": ["mini-dungeon", "mini-characters"], "rpg": ["mini-dungeon", "mini-characters"],
    "tower": ["tower-defense-kit"], "survival": ["survival-kit", "nature-kit"], "city": ["hexagon-kit", "city-kit-roads"],
    "strategy": ["hexagon-kit"], "castle": ["castle-kit"],
}
# words a design uses -> words the Kenney file names use
SYNONYMS: Dict[str, List[str]] = {
    "ship": ["craft"], "spaceship": ["craft"], "starship": ["craft"], "vessel": ["craft"], "fighter": ["craft"], "shuttle": ["craft"],
    "freighter": ["craft", "cargo"], "crate": ["crate", "box", "barrel"], "box": ["crate", "box", "barrel"], "barrel": ["barrel", "fuel"],
    "asteroid": ["meteor", "rock"], "cell": ["fuel", "battery", "cell"], "planet": ["terrain", "crater"], "station": ["hangar", "structure", "platform"],
    "vehicle": ["car", "craft"], "rock": ["rock", "cliff", "stone"], "boulder": ["rock", "stone"], "cactus": ["cactus", "plant"], "automobile": ["car"], "coin": ["coin"], "tower": ["tower"], "tree": ["tree"],
}
_GENERIC = {"sprite", "image", "icon", "png", "asset", "player", "enemy", "hint", "model", "object", "item", "thing", "star", "system", "world", "level", "main", "the", "and", "game", "3d"}


def _words(text: str) -> List[str]:
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=\D)(?=\d)", " ", str(text))
    return [w for w in re.split(r"[^A-Za-z0-9]+", spaced.lower()) if len(w) > 2]


def kits_for(genre: str, keywords: List[str]) -> List[str]:
    """Kit slugs to search: the genre's kits first, then any kit whose tags the keywords hit."""
    from .kits3d import KITS
    slugs: List[str] = []
    for w in _words(genre):
        for s in GENRE_KITS.get(w, []):
            if s not in slugs:
                slugs.append(s)
    want = set(_words(" ".join(map(str, keywords))))
    for slug, meta in KITS.items():
        if meta.get("kind") == "models" and slug not in slugs and want & {t for tag in meta["tags"] for t in _words(tag)}:
            slugs.append(slug)
    return slugs


def rank(keywords: List[str], files: List[str]) -> List[Tuple[int, str]]:
    """[(score, file stem)] best first, only files whose name carries a wanted word (directly or through a synonym)."""
    player = any(w in ("player", "hero") for w in _words(" ".join(map(str, keywords))))
    direct: List[str] = []
    synonym: List[str] = []
    for w in _words(" ".join(map(str, keywords))):
        if w in _GENERIC:
            continue
        direct.append(w)
        synonym += SYNONYMS.get(w, [])
    # "cargo crate" is a crate, not a cargo ship: when the phrase has a modifier and a head noun, the name must carry the head noun
    # (or a synonym of it); a name that has only the modifier is a different object.
    first = [w for w in _words(str(keywords[0])) if w not in _GENERIC] if keywords else []
    head = {first[-1], *SYNONYMS.get(first[-1], [])} if len(first) >= 2 else set()
    scored = []
    for f in files:
        stem = Path(f).stem
        bag = set(_words(stem))
        if head and not bag & head:
            continue
        d_hits, s_hits = {w for w in direct if w in bag}, {w for w in synonym if w in bag} - set(direct)
        if d_hits or s_hits:
            # a word the design used beats one reached through a synonym (crate -> crate, not craft_cargo); fewer words in the
            # name = a more specific match
            bias = 2 if player and bag & {"speeder", "racer"} else 0       # the player's own craft: a fast one, not a freighter
            scored.append((12 * len(d_hits) + 6 * len(s_hits) - len(bag) + bias, stem))
    return sorted(scored, key=lambda t: (-t[0], t[1]))


def fetch_kit3d_model(entity_id: str, keywords: List[str], genre: str, dest_root: Path) -> Optional[AssetResult]:
    """Copy the best matching model of the genre's kits into dest_root/<entity_id>/ and describe it, or None when no kit has one."""
    try:
        from . import kits3d
    except Exception:
        return None
    for slug in kits_for(genre, keywords):
        try:
            d = kits3d.fetch_kit(slug)
            import json
            meta = json.loads((d / "kit.json").read_text(encoding="utf-8"))
        except Exception:
            continue
        files = [f for f in meta["files"] if f.lower().endswith(".glb") and Path(f).stem.lower() != "preview"]
        ranked = rank(keywords, files)
        if not ranked:
            continue
        stem = ranked[0][1]
        rel = next(f for f in files if Path(f).stem == stem)
        out = Path(dest_root) / entity_id
        out.mkdir(parents=True, exist_ok=True)
        target = out / Path(rel).name
        shutil.copyfile(d / rel, target)
        tex = d / "models" / "Textures"
        if tex.is_dir():
            (out / "Textures").mkdir(exist_ok=True)
            for t in tex.iterdir():
                shutil.copyfile(t, out / "Textures" / t.name)
        return AssetResult(entity_id=entity_id, file_path=target.resolve(), license="CC0", attribution=meta.get("attribution", "Kenney (www.kenney.nl)"),
                           source_url=meta.get("source", f"https://kenney.nl/assets/{slug}"),
                           pack_name=f"Kenney {slug.replace('-', ' ').title()}: {stem}", tier_used=1)
    return None
