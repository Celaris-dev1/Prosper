"""Compose a bigger template from a small three.js seed: copy the seed, install the add-ons that fit its template at the
requested scale (host.js, index.js and each add-on's sources) and relabel it. The small template's glue already imports
addons/host.js and addons/index.js and emits the family's events, so no code is rewritten.

    python -m conductor.addons compose threejs__city_builder__small medium
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict, List

from conductor import addons

SEEDS = Path(__file__).resolve().parents[1] / "skill_seeds"


FAMILY_OF_GENRE = {"city_builder": "strategy_3d", "third_person_3d": "dungeon_3d", "survival_coop_3d": "survival_3d"}      # a seed's add-on family is its genre unless named here


def compose(small: str, scale: str, family: str = "", dest: str = "") -> Dict[str, Any]:
    src = SEEDS / small
    if not (src / "SKILL.json").is_file():
        raise FileNotFoundError(f"no seed {small}")
    meta = json.loads((src / "SKILL.json").read_text(encoding="utf-8"))
    if meta.get("platform") != "threejs":
        raise ValueError("compose is for three.js seeds (Phaser builds install add-ons through the generated glue)")
    out = SEEDS / (dest or small.replace("__small", f"__{scale}"))
    if out == src:
        raise ValueError("destination equals the small seed")
    family = family or FAMILY_OF_GENRE.get(meta["genre"], meta["genre"])
    template_id = f"threejs.{meta['genre']}.small"
    chosen = addons.select(family, scale, "", template=template_id)
    keep = (out / "pack.json").read_text(encoding="utf-8") if (out / "pack.json").is_file() else None   # requires/knobs are set by hand and survive a re-compose
    if out.exists():
        shutil.rmtree(out)
    def skip(d: str, names: List[str]) -> List[str]:   # the manifest and the built bundle are regenerated; the sources are not
        here = Path(d)
        return [n for n in names if n == "__pycache__" or (here == src and n == "pack.json") or (here == src / "units" and n == "main.js")]
    shutil.copytree(src, out, ignore=skip)
    units = out / "units"
    shutil.rmtree(units / "addons", ignore_errors=True)
    for rel, text in addons.files_3d(chosen):
        f = units / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    extra = "; ".join(a.get("summary", a["id"]) for a in chosen)
    meta.update(scale=scale, name=meta["name"].replace("(small)", f"({scale})"), project_id=meta.get("project_id", "").replace("small", scale) or f"seed-{meta['genre']}-{scale}",
                description=meta["description"] + (f" Add-ons ({scale}): " + extra if chosen else ""), addons=[a["id"] for a in chosen],
                addon_packs=[f"threejs.{a['dir'].parent.name}.{a['id']}" for a in chosen], knobs_from=small)
    if keep:
        (out / "pack.json").write_text(keep, encoding="utf-8")
    (out / "SKILL.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"seed": out.name, "addons": [a["id"] for a in chosen], "path": str(out)}


def main(argv: List[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    r = compose(argv[0], argv[1])
    print(f"{r['seed']}: add-ons {', '.join(r['addons']) or 'none'}")
    return 0
