"""Generated cast for template games: fill a template's hero, pickup and scenery model slots with models made by open
image-to-3D models, all drawn in one style so the game reads as one art direction.

Why: on the AA bar, primitive, kit and KayKit models all score "simple models" (5-6), and professional KayKit renders
score the same (Docs/AA-LOOP.md, 20:14 calibration). A showcase whose whole cast came from FLUX concepts and TRELLIS
meshes reached models 7.0 and overall 7.0 / 7.0 (06:10 entry). This step brings that to pipeline games.

Off unless PROSPER_GENCAST=1. Needs HF_TOKEN (more tokens in HF_TOKEN_2.. are tried in turn when one runs out of
quota). Generated models are cached in GENCAST_DIR by a hash of their prompt, so a prompt is generated once.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_ASSETS = Path(__file__).resolve().parents[1] / "scripts" / "assets"
CACHE = Path(os.getenv("GENCAST_DIR", "/workspace/gencast"))

# template model-name pattern -> (role, fit mode, prompt template); {theme} is the game's one-line subject
SLOTS: List[Tuple[str, str, str, str]] = [
    (r"^character", "hero", "height", "the player character of {theme}, full body, standing"),     # the template's chosen character
    (r"^character", "enemy", "height", "an enemy creature of {theme}, full body, standing"),     # its other characters
    (r"^(coin|star|gem)", "pickup", "height", "the collectible pickup of {theme}, a single chunky item"),
    (r"^(?!.*snow)tree", "tree", "height", "a whimsical tree that fits {theme}"),
    (r"^(rock|rocks|stone|boulder)", "rock", "height", "a mossy boulder cluster that fits {theme}"),
    (r"^(bush|flowers?|plant)", "bush", "height", "a round flowering bush that fits {theme}"),
]


def enabled() -> bool:
    return os.getenv("PROSPER_GENCAST", "0") == "1"


def tokens() -> List[str]:
    out = [os.getenv("HF_TOKEN", "")] + [os.getenv(f"HF_TOKEN_{i}", "") for i in range(2, 10)]
    return [t for t in out if t]


def _key(prompt: str) -> str:
    return hashlib.sha1(prompt.encode()).hexdigest()[:16]


def theme_of(brief: str) -> str:
    first = re.split(r"[.\n]", brief.strip())[0]
    return first[:160] or "a colourful 3D platformer"


def generate(prompt: str) -> Optional[Path]:
    """Cached: returns CACHE/<key>.glb, generating it (FLUX concept -> TRELLIS -> card cleanup) when missing."""
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{_key(prompt)}.glb"
    if out.is_file():
        return out
    if str(_ASSETS) not in sys.path:
        sys.path.insert(0, str(_ASSETS))
    import img2model
    from clean_cards import clean
    for tok in tokens() or [""]:
        os.environ["HF_TOKEN"] = tok
        try:
            raw = img2model.make(CACHE / f"{_key(prompt)}.gen.glb", prompt)
            try:
                clean(raw, out)
            except Exception as e:
                print(f"[gencast] clean skipped: {e}")
                shutil.copy(raw, out)
            (CACHE / f"{_key(prompt)}.json").write_text(json.dumps({"prompt": prompt}), encoding="utf-8")
            return out
        except Exception as e:
            print(f"[gencast] {str(e)[:160]}")
    return None


def plan(units: Path, brief: str) -> Dict[str, Tuple[str, str]]:
    """{glb path: (role, prompt)} for the template's slots; one prompt per role so every slot of a role matches."""
    theme = theme_of(brief)
    hero = ""
    for m in (units / "asset_manifest").glob("*.json"):
        try:
            hero = str(json.loads(m.read_text(encoding="utf-8")).get("character") or hero)
        except (OSError, ValueError, AttributeError):
            pass
    out: Dict[str, Tuple[str, str]] = {}
    for glb in sorted(units.rglob("*.glb")):
        for pat, role, _mode, tmpl in SLOTS:
            if not re.search(pat, glb.stem, re.I):
                continue
            if role == "hero" and not (hero and glb.stem.endswith(hero)):
                continue
            out[str(glb)] = (role, tmpl.format(theme=theme))
            break
    return out


def _simplify(glb: Path, ratio: float = 0.35) -> None:
    """Cut a generated model to about a third of its triangles with gltfpack (keeps UVs and textures), so a scene of them
    fits the play gate's triangle budget. Leaves the file as it is when gltfpack is missing or fails."""
    import subprocess
    out = glb.with_suffix(".s.glb")
    try:
        subprocess.run(["npx", "--yes", "gltfpack@0.21.0", "-i", str(glb), "-o", str(out), "-si", str(ratio), "-noq"],
                       check=True, capture_output=True, timeout=300)
        if out.is_file() and out.stat().st_size > 0:
            out.replace(glb)
    except Exception as e:
        print(f"[gencast] simplify skipped: {type(e).__name__}")
        out.unlink(missing_ok=True)


def run(units: Path, brief: str, max_new: int = 6) -> Dict[str, str]:
    """Swap template models for generated ones; returns {model stem: role}. Never raises."""
    if str(_ASSETS) not in sys.path:
        sys.path.insert(0, str(_ASSETS))
    from swap_fit import fit
    done: Dict[str, str] = {}
    made = 0
    try:
        for path, (role, prompt) in plan(Path(units), brief).items():
            cached = (CACHE / f"{_key(prompt)}.glb").is_file()
            if not cached and made >= max_new:
                continue
            src = generate(prompt)
            if src is None:
                continue
            made += 0 if cached else 1
            glb = Path(path)
            tmp = glb.with_suffix(".gen.glb")
            fit(glb, src, tmp, "height")
            _simplify(tmp)
            tmp.replace(glb)
            done[glb.stem] = role
    except Exception as e:
        print(f"[gencast] stopped: {type(e).__name__}: {e}")
    return done
