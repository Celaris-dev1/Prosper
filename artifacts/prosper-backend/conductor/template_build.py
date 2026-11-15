"""Template-first builds.

A brief whose genre maps to a hand-made, gate-verified template seed (conductor/skill_seeds/<platform>__<family>__<scale>)
is built from that seed instead of from scratch: the seed's units are copied into the project, its knobs (title, layout,
difficulty, colours, time of day ...) are filled from the brief by one text-only LLM call and validated against the knob
schema, and the result goes through the same play gate as any other build. LLM-written units never reach the scene, so
the build keeps the template's art direction, models and lighting.

On by default for three.js: a 3D request that matches a gated three.js seed is built from it. 2D (Phaser) seeds are used
only with PROSPER_TEMPLATE_FIRST=1, or when the user turned a template of their own on as a starting point.
PROSPER_TEMPLATE_FIRST=0 turns the whole path off. Any miss (no matching seed, gate fails) returns None and the caller
falls back to the normal decompose-and-build path.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SEEDS = Path(__file__).resolve().parent / "skill_seeds"
from core.protected_assets import seeds_dir
_SKIP = shutil.ignore_patterns("node_modules", "__pycache__", ".git")


def _flag() -> str:
    v = os.getenv("PROSPER_TEMPLATE_FIRST", "")
    return v if v in ("0", "1") else ""


def enabled() -> bool:
    """Whether a template build is tried at all. Which engines it covers is decided per request by enabled_for."""
    return _flag() != "0"


def enabled_for(engine: Optional[str]) -> bool:
    """three.js seeds are on unless switched off; Phaser seeds need the switch (or a user template, see _user_seed)."""
    if _flag():
        return _flag() == "1"
    return engine == "threejs"


def _has_user_start() -> bool:
    """Off by default, except that a user who turned a template of their own on as a starting point has asked for it."""
    try:
        from conductor.packs import user_packs
        return bool(user_packs.start_templates("phaser") or user_packs.start_templates("threejs"))
    except Exception:
        return False


def _engine(platform: str) -> Optional[str]:
    p = (platform or "").lower()
    if "three" in p or p in ("3d", "web3d"):
        return "threejs"
    if "phaser" in p or p in ("", "js", "html5", "web"):
        return "phaser"
    return None


def engine_for(platform: str, genre: str, text: str) -> Optional[str]:
    """The template engine for a request. This runs before the planner's engine routing, so it repeats its rule: a named
    engine is kept (a 2D request naming three.js goes to Phaser); with none named, a 3D request goes to the default 3D
    engine, and so does a request whose genre label is the name of a gated 3D seed with no 2D seed of that name
    ("curling", "bowling": games Prosper only has in 3D) unless the brief says 2D outright."""
    from conductor import platform_routing as R
    p = (platform or "").strip().lower().split("+")[0].replace(".", "")
    if p in ("", "phaser", "javascript", "js", "generic-web", "generic", "threejs", "three", "3d", "web3d", "html5", "web"):
        named_3d = p in ("threejs", "three", "3d", "web3d")
        if R.dimension_of(genre, text) == "3d":
            eng = "threejs" if named_3d else R.default_3d_engine()
            return eng if eng == "threejs" else None
        if R.has_2d_cue(genre, text):
            return "phaser"
        if named_3d:
            return "threejs"        # the caller chose three.js and the brief does not say 2D
        slug = re.sub(r"[^a-z0-9]+", "_", (genre or "").lower()).strip("_")
        if slug and R.default_3d_engine() == "threejs" and not any(seeds_dir().glob(f"phaser__{slug}__*")):
            for cand in (slug, slug + "_3d"):
                if any(_gated(d) for d in seeds_dir().glob(f"threejs__{cand}__*")):
                    return "threejs"
        return "phaser"
    return _engine(platform)


def _family(engine: str, genre: str, text: str) -> str:
    from conductor import game_families as gf
    if engine == "threejs":
        return gf.family_of_3d(genre, text)
    return gf.family_of(genre, text)


def _gated(seed: Path) -> bool:
    try:
        m = json.loads((seed / "pack.json").read_text())
    except Exception:
        return False
    return (m.get("verified") or {}).get("level") == "gated" and (seed / "units").is_dir()


def match_seed(platform: str, genre: str, text: str, scale: str = "small") -> Optional[Path]:
    """The gated seed for this brief, preferring the asked scale, then small, medium, large."""
    eng = _engine(platform)
    if not eng:
        return None
    fam = _family(eng, genre, text)
    if eng == "threejs":
        # a genre label that names a 3D template outright ("space_trader", "strategy") beats the keyword guess
        slug = re.sub(r"[^a-z0-9]+", "_", (genre or "").lower()).strip("_")
        for cand in (slug, slug + "_3d"):
            if slug and any(_gated(d) for d in seeds_dir().glob(f"threejs__{cand}__*")):
                fam = cand
                break
    if fam.startswith("unknown"):
        return None
    # seeds of this family: 3D seeds are named by family; 2D seeds by genre (platformer, runner) with the family in pack.json
    by_genre: Dict[str, Dict[str, Path]] = {}
    for d in sorted(seeds_dir().glob(f"{eng}__*__*")):
        _, g, sc = d.name.split("__", 2)
        try:
            pf = (json.loads((d / "pack.json").read_text()).get("family") or "").split(":")[-1]
        except Exception:
            continue
        if (g == fam or pf == fam) and _gated(d):
            by_genre.setdefault(g, {})[sc] = d
    if not by_genre:
        return None
    # 2D families are broad (top_down_action covers shooter, breakout, twinstick; turn_based covers card games and RPG
    # battles), so a 2D seed must name its own genre in the brief: title words count most, then the description, then
    # the genre label. No mention -> no template (a checkers brief must not become a card game). 3D seeds are one per
    # family, so the family match is enough there.
    title = (text.split("  ")[0] if "  " in text else text).lower()
    def score(g: str) -> int:
        w = re.compile(rf"\b{re.escape(g.replace('_', ' '))}")
        return 3 * bool(w.search(title)) + bool(w.search(text.lower())) + 2 * bool(w.search((genre or "").lower()))
    def aa(g: str) -> float:
        # PROSPER_AA_PREFER=1: the seed with the best measured AA score ("aa_score" in SKILL.json) wins in its family
        if os.getenv("PROSPER_AA_PREFER", "0") != "1":
            return 0.0
        try:
            return max(float(json.loads((d / "SKILL.json").read_text()).get("aa_score", 0)) for d in by_genre[g].values())
        except Exception:
            return 0.0
    ranked = sorted(by_genre, key=lambda g: (-aa(g), -(eng == "threejs" and g == fam), -score(g), g))
    g = ranked[0]
    if eng != "threejs" and score(g) == 0:
        return None
    order = [scale] + [s for s in ("small", "medium", "large") if s != scale]
    return next((by_genre[g][s] for s in order if s in by_genre[g]), None)


def _user_seed(platform: str, genre: str, text: str) -> Optional[Path]:
    """A user template whose name, tags or summary clearly match the brief (at least two shared words, or the whole name)."""
    eng = _engine(platform)
    if not eng:
        return None
    try:
        from conductor.packs import user_packs, reference_index as ri
        cands = user_packs.start_templates(eng)
    except Exception:
        return None
    want = set(ri.tokens(f"{genre} {text}"))
    best, best_score = None, 0
    for c in cands:
        name = set(ri.tokens(c["name"] or ""))
        own = name | set(ri.tokens(" ".join(c["tags"]))) | set(ri.tokens(c["summary"] or ""))
        score = len(want & own) + 2 * bool(name and name <= want)
        if score >= 2 and score > best_score:
            best, best_score = c["path"], score
    return best


def _content(seed: Path) -> Path:
    return seed / "units" if (seed / "units").is_dir() else seed


def knobs(seed: Path) -> List[Dict[str, Any]]:
    try:
        return list(json.loads((seed / "pack.json").read_text()).get("knobs") or [])
    except Exception:
        return []


_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def validate(ks: List[Dict[str, Any]], values: Dict[str, Any]) -> Dict[str, Any]:
    """Keep only values that pass the knob schema; everything else falls back to the default."""
    from conductor.packs.manifest import knob_value_problems
    out: Dict[str, Any] = {}
    for k in ks:
        key = k.get("key") or k.get("name")
        v = values.get(key, values.get(k.get("name")))
        if v is None:
            continue
        if k.get("type") == "int" and isinstance(v, float) and v.is_integer():
            v = int(v)
        if k.get("type") == "string" and isinstance(v, str):
            # colour knobs (default "#rrggbb") must stay colours
            if isinstance(k.get("default"), str) and _HEX.match(k["default"]) and not _HEX.match(v):
                continue
            v = v.strip()[:40]
            if not v:
                continue
        if not knob_value_problems(k, v):
            out[key] = v
    return out


_SYSTEM = ("You configure a game template from a player's brief. Answer with one JSON object only: "
           "knob key -> value. Use only the listed keys and only allowed values. Pick values that match the "
           "brief's theme, mood and colours. Keep titles short and in capitals.")


# The world theme: a "theme" key in config.json, read by the 3D runtime (runtime/Look.js) and the 2D look layer (prosper-look2d.js)
THEMES = ["day", "dusk", "night", "neon", "overcast", "desert", "snow", "space", "noir", "pastel"]
THEME_KNOB = {"name": "theme", "key": "theme", "type": "choice", "choices": THEMES, "default": "day",
              "doc": "World look: sky, light, fog. Pick what the brief's setting implies (snow for ice/winter, desert for "
                     "canyon/sand, night for haunted/horror, neon for cyber/synthwave, space for orbit/asteroids, noir for black-and-white/detective/film noir, pastel for cute/soft/cosy)"}


def _is_3d(seed: Path) -> bool:
    return seed.name.startswith("threejs__")


def fill_knobs(seed: Path, title: str, brief: str, ask=None) -> Dict[str, Any]:
    ks = knobs(seed) + [THEME_KNOB]          # 3D: runtime/Look.js; 2D: prosper-look2d.js reads the same config key
    if not ks:
        return {}
    lines = []
    for k in ks:
        key = k.get("key") or k.get("name")
        rng = (f" one of {k['choices']}" if k.get("choices") else
               f" {k.get('type')} {k.get('min', '')}..{k.get('max', '')}" if k.get("type") in ("int", "float") else
               f" {k.get('type')}")
        lines.append(f"- {key}:{rng} (default {k.get('default')!r}) {k.get('doc', '')}")
    prompt = f"Game title: {title}\nBrief: {brief}\n\nKnobs:\n" + "\n".join(lines)
    values: Dict[str, Any] = {}
    try:
        if ask is None:
            ask = _ask_json
        got = ask(_SYSTEM, prompt)
        if isinstance(got, dict):
            values = got
    except Exception as e:
        print(f"[template-first] knob fill failed: {e}")
    out = validate(ks, values)
    # the player's own title always wins over the template's
    tk = next((k for k in ks if (k.get("key") or k.get("name")) == "title" and k.get("type") == "string"), None)
    if tk and title:
        out["title"] = title.strip().upper()[:40]
    return out


def _ask_json(system: str, prompt: str) -> Optional[Dict[str, Any]]:
    """One short JSON answer: the pipeline's text chain first (many providers), the vision chain as a fallback."""
    from conductor.judging import vision
    text = None
    try:
        import asyncio
        from core.llm import llm_call
        out = asyncio.run(llm_call(prompt, system=system, max_tokens=600))
        text = out[0] if isinstance(out, tuple) else out
        text = getattr(text, "content", text)
    except Exception as e:
        print(f"[template-first] text chain failed: {e}")
    got = vision.parse_json(text or "") if isinstance(text, str) else None
    if not isinstance(got, dict):
        got = vision.parse_json(vision.ask(system, prompt) or "")
    return got


def write_config(units: Path, values: Dict[str, Any]) -> Path:
    cfg = units / "asset_manifest" / "config.json"
    base: Dict[str, Any] = {}
    if cfg.is_file():
        try:
            base = json.loads(cfg.read_text())
        except Exception:
            base = {}
    base.update(values)
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps(base, indent=2))
    return cfg


def materialize(seed: Path, project_dir: Path, title: str, brief: str, ask=None) -> Tuple[Path, Dict[str, Any]]:
    units = project_dir / "units"
    if units.exists():
        shutil.rmtree(units)
    shutil.copytree(_content(seed), units, ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".git", "pack.json"))
    values = fill_knobs(seed, title, brief, ask=ask)
    write_config(units, values)       # a 3D "theme" rides in config.json; the shared runtime's Look.js reads it
    return units, values


def gate(units: Path, platform: str, family: str, pid: str) -> Dict[str, Any]:
    import importlib.util
    backend = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("prosper_repair_check", backend / "scripts" / "repair_check.py")
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)  # type: ignore[union-attr]
    return rc.check(units, platform, family, pid=pid)


def build(spec: Any, workspace: Path, store: Any = None, ask=None, gate_fn=None) -> Optional[Dict[str, Any]]:
    """Build `spec` from a template. Returns the play verdict when it passed, else None (caller falls back)."""
    text = f"{spec.title}  {getattr(spec, 'one_liner', '') or ''} {spec.description}"
    eng = engine_for(spec.platform or "", spec.genre or "", text)
    if not eng:
        return None
    seed = _user_seed(eng, spec.genre or "", text) or (match_seed(eng, spec.genre or "", text) if enabled_for(eng) else None)
    if not seed and eng == "threejs" and enabled_for(eng):
        seed = _nearest_seed(spec.genre or "", text)
    if not seed:
        return None
    fam = seed.name.split("__")[1] if seed.name.count("__") >= 2 else (spec.genre or "user")
    pdir = Path(workspace) / "projects" / spec.id
    print(f"[template-first] {spec.id}: building from {seed.name}")
    _event(store, spec.id, "build.started", {"title": spec.title, "unit_count": 0, "template": seed.name})
    units, values = materialize(seed, pdir, spec.title, text, ask=ask)
    _event(store, spec.id, "template.applied", {"template": seed.name, "knobs": values})
    if eng == "threejs":
        _kaykit(units, store, spec.id)
        _gencast(units, text, store, spec.id)
        _cast(units, pdir, text, store, spec.id)
    platform = "threejs" if eng == "threejs" else "phaser+js"
    try:
        v = (gate_fn or gate)(units, platform, fam, spec.id)
    except Exception as e:
        v = {"verdict": "not-run", "detail": f"{type(e).__name__}: {e}"}
    v = {k: v[k] for k in v if k != "frames"}
    _event(store, spec.id, "browser.play", {**v, "template": seed.name})
    if v.get("verdict") != "playable":
        print(f"[template-first] {spec.id}: gate said {v.get('verdict')}, falling back")
        return None
    if eng == "threejs":
        try:
            from conductor import frame_tune
            if frame_tune.enabled():
                ft = frame_tune.tune(units, spec.description or text, pdir / "frame_tune")
                if ft:
                    _event(store, spec.id, "template.framing", ft)
        except Exception as e:
            print(f"[template-first] {spec.id}: framing tune skipped: {type(e).__name__}: {e}")
    _event(store, spec.id, "build.completed", {"results": 0, "failed": 0, "template": seed.name})
    return v


def _nearest_seed(genre: str, text: str) -> Optional[Path]:
    """No 3D template names this genre: let a model pick the closest one to retheme (an underwater explorer plays
    like a flight game, a third-person shooter like an arena shooter). A themed template scores far above a build
    written from scratch on the AA bar (4-6 against 2-3), so a near fit beats none. None when nothing is close."""
    fams = sorted({d.name.split("__")[1] for d in seeds_dir().glob("threejs__*__*") if _gated(d)})
    if not fams:
        return None
    try:
        from conductor import model_shop as ms
        out = ms._ask("You map a game brief to the closest existing 3D game template. Reply with one JSON object only.",
                      f"Brief (genre label: {genre}):\n{text[:2000]}\n\nTemplates: {', '.join(fams)}\n\n"
                      "Pick the template whose core controls and loop are closest (movement style, camera, goal), "
                      "so retheming its look and models gives this game. If none is close, pick \"none\".\n"
                      'JSON: {"template": "<name or none>", "why": "short"}', (), 600)
        d = ms._json(out) or {}
    except Exception as e:
        print(f"[template-first] nearest template: {type(e).__name__}: {e}")
        return None
    fam = d.get("template")
    if fam not in fams:
        return None
    print(f"[template-first] no template for {genre!r}; nearest is {fam} ({str(d.get('why', ''))[:80]})")
    return match_seed("threejs", fam, text)


_KAYKIT = Path(__file__).resolve().parents[1] / "assets_lib" / "kaykit"
_KAYKIT_SCENERY = [            # (template model name pattern, KayKit replacements; one is picked per file, by name hash)
    (r"^(?!.*snow).*pine", ["tree_4_b"]),
    (r"^tree(?!.*snow)", ["tree_1_a", "tree_2_b", "tree_3_a"]),
    (r"^(bush|shrub|plant|flowers?)$", ["bush_1_a", "bush_2_c", "bush_4_b"]),
    (r"^(rock|rocks|stone|boulder)s?$", ["rock_1_a", "rock_2_c", "rock_3_e"]),
]


def _kaykit(units: Path, store: Any, pid: str) -> None:
    """Swap generic scenery models (trees, bushes, rocks) for KayKit CC0 ones fitted to the same box.
    Off unless PROSPER_KAYKIT=1: on aa01 it was neutral on the AA bar (Docs/AA-LOOP.md, 15:14 tick)."""
    if os.getenv("PROSPER_KAYKIT", "0") != "1" or not _KAYKIT.is_dir():
        return
    try:
        import re as _re
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "assets"))
        from swap_fit import fit
        done = {}
        for glb in units.rglob("*.glb"):
            for pat, picks in _KAYKIT_SCENERY:
                if _re.search(pat, glb.stem, _re.I):
                    src = _KAYKIT / (picks[sum(map(ord, glb.stem)) % len(picks)] + ".glb")
                    if src.is_file():
                        tmp = glb.with_suffix(".kk.glb")
                        fit(glb, src, tmp, "height")
                        tmp.replace(glb)
                        done[glb.stem] = src.stem
                    break
        if done:
            print(f"[template-first] {pid}: kaykit {done}")
            _event(store, pid, "template.kaykit", {"swapped": done})
    except Exception as e:
        print(f"[template-first] {pid}: kaykit skipped: {type(e).__name__}: {e}")


def _gencast(units: Path, brief: str, store: Any, pid: str) -> None:
    """Generated cast (conductor/gencast.py): hero, enemies, pickups and scenery from open image-to-3D models in one
    style. Off unless PROSPER_GENCAST=1. When it swaps the hero, the model shop's cast is skipped for those slots."""
    try:
        from conductor import gencast
        if not gencast.enabled():
            return
        done = gencast.run(units, brief)
        if done:
            print(f"[template-first] {pid}: gencast {done}")
            _event(store, pid, "template.gencast", {"swapped": done})
            (units / ".gencast.json").write_text(json.dumps(done), encoding="utf-8")
    except Exception as e:
        print(f"[template-first] {pid}: gencast skipped: {type(e).__name__}: {e}")


def _cast(units: Path, pdir: Path, brief: str, store: Any, pid: str) -> None:
    """Replace the template's generic hero, enemies and pickup with models the shop builds for this brief.
    Off unless the model shop is on; any failure leaves the template's own models in place."""
    try:
        from conductor import model_shop as ms
        if not ms.enabled():
            return
        if (units / "asset_manifest" / ".castlock").is_file():
            return          # the template ships a judged, generated cast (Sky Islands); kit models would lower it
        names = sorted({p.stem for p in units.rglob("*.glb")})
        # templates that build characters in code name them in asset_manifest/castable.json (runtime/Cast.js swaps them)
        castable = {}
        try:
            castable = json.loads((units / "asset_manifest" / "castable.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        names += [k for k in castable if k not in names]
        if not names:
            return
        roles = "".join(f"\nTemplate character '{k}': {v}" for k, v in castable.items())
        p = ms.cast_plan(brief + roles, names)
        if not p:
            return
        man = ms.run(brief, pdir, preset=p)
        made = {m["name"] for m in (man or {}).get("models", [])}
        gen = {}
        try:
            gen = json.loads((units / ".gencast.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        cast = {a: n for a, n in p["cast"].items() if n in made and a not in gen}
        if not cast:
            return
        man["cast"] = cast
        (ms.shop_dir(pdir) / "manifest.json").write_text(__import__("json").dumps(man, indent=1), encoding="utf-8")
        ms.inject(units, pdir)
        ms.inject_cast(units, cast)
        print(f"[template-first] {pid}: cast {cast}")
        _event(store, pid, "template.cast", {"cast": cast})
    except Exception as e:
        print(f"[template-first] {pid}: cast skipped: {type(e).__name__}: {e}")


def _event(store: Any, pid: str, kind: str, payload: Dict[str, Any]) -> None:
    if store is None:
        return
    try:
        from conductor.models import BuildEvent
        store.append_event(BuildEvent(project_id=pid, unit_id=None, kind=kind, payload=payload))
    except Exception as e:
        print(f"[template-first] event {kind} not stored: {e}")
