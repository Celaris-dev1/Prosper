"""Made-to-order models for three.js builds the LLM path writes.

A raw three.js build used to get its models from whichever unit happened to need them, in a few lines between the
game logic: a box for the player, a cone for a tree. Here the models are a job of their own, done before the units
are built:

  1. plan(brief)        one call: the art plan. A palette, the 3-7 objects worth modelling, and what fills the world.
  2. make each object   one call per object that writes nothing but that object's factory, from 8-25 parts.
  3. look at it         the factory is rendered alone (render.cjs) and the picture goes back to a vision model with
                        "is this a <thing>?". A poor score gets one revision, with the picture and the defects.
  4. ship               the factories that rendered go to <units>/prosper/models/, with prosper/models.js in front:
                        `ProsperModels.make('bear', { height: 1.4 })`. The units are told what exists (contract()).

Every step is best effort: no provider, a failed render or a bad reply leaves that model out and the build goes on as
it did before. PROSPER_MODEL_SHOP=0 turns it off. Keys come from ~/.prosper/providers.json through judging.vision and
are never logged.
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

_HERE = Path(__file__).resolve().parent
RENDER = _HERE / "render.cjs"
RUNTIME = _HERE / "models.js"
MAX_MODELS = 7
PASS_SCORE = 7            # the vision check's 0-10 "reads as the thing"; below it the model gets one revision
_NAME = re.compile(r"[^a-z0-9]+")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

Ask = Callable[[str, str, Sequence[str], int], Optional[str]]


def enabled() -> bool:
    return os.environ.get("PROSPER_MODEL_SHOP", "1") != "0"


def shop_dir(project_dir: Path) -> Path:
    return Path(project_dir) / "model_shop"


# ── provider call ─────────────────────────────────────────────────────────────
def _ask(system: str, prompt: str, images: Sequence[str] = (), max_tokens: int = 6000) -> Optional[str]:
    """One chat call (with pictures when given) on the providers the pipeline already uses. The order is shuffled so
    parallel calls spread over the keys; None when nobody answered."""
    from conductor.judging import vision
    provs = vision._providers()
    random.shuffle(provs)
    for p in provs[:4]:
        content: list = [{"type": "text", "text": prompt}]
        for im in images:
            content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + vision._b64(im)}})
        body = {"model": p["model"], "temperature": 0.3, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": content if images else prompt}]}
        if "glm" in (p["model"] or "").lower():
            body["reasoning_effort"] = "low"          # GLM spends the whole budget thinking otherwise
        d = vision._post(p["base_url"] + "/chat/completions", body,
                         {"Content-Type": "application/json", "Authorization": "Bearer " + p["api_key"]})
        try:
            text = (d["choices"][0]["message"]["content"] or "").strip()
        except (TypeError, KeyError, IndexError):
            text = ""
        if text:
            return text
    return None


def _json(text: Optional[str]) -> Optional[dict]:
    from conductor.judging import vision
    return vision.parse_json(text)


def slug(name: str) -> str:
    return _NAME.sub("_", (name or "").lower()).strip("_")[:32]


# ── 1. the art plan ───────────────────────────────────────────────────────────
PLAN_SYSTEM = ("You are the art director of a small low-poly 3D browser game. You decide what is worth modelling and "
               "the colours of the game. Reply with one JSON object only.")
PLAN_PROMPT = """Game brief:
{brief}

Write the art plan as JSON:
{{
  "palette": {{"primary": "#rrggbb", "secondary": "#rrggbb", "ground": "#rrggbb", "dark": "#rrggbb", "light": "#rrggbb", "accent": "#rrggbb"}},
  "models": [{{"name": "snake_case", "what": "one sentence: what it is and what it looks like", "role": "player|enemy|goal|pickup|vehicle|prop|scenery", "height": 1.8}}],
  "world": {{"setting": "five words", "scenery": ["names of the scenery models that fill the world around the play area"]}}
}}
Rules:
- palette: six colours that belong together and fit the brief. `ground` is the natural colour of the terrain the game is played on (grass green in a forest or field, sand in a desert, white in snow, grey stone in a city or dungeon). `accent` is a saturated colour kept for what the player must notice.
- models: {lo} to {hi} entries, the things the player looks at most. Always the player (or the player's vehicle), each kind of enemy or rival, the goal or main building, the main pickup, and two or three `scenery` models for the world (a tree, a rock, a lamp post, a crate: whatever this setting has). Not the ground, walls, sky, HUD or effects.
- height: the real height in metres (a person 1.8, a tree 5, a coin 0.5, a house 5, a car 1.4).
- name: short, lower-case, snake_case, unique."""


def plan(brief: str, ask: Ask = _ask, lo: int = 4, hi: int = MAX_MODELS) -> Optional[Dict[str, Any]]:
    d = _json(ask(PLAN_SYSTEM, PLAN_PROMPT.format(brief=brief.strip()[:3000], lo=lo, hi=hi), (), 2500))
    if not d:
        return None
    pal = {k: v for k, v in (d.get("palette") or {}).items() if isinstance(v, str) and _HEX.match(v)}
    models, seen = [], set()
    for m in d.get("models") or []:
        if not isinstance(m, dict):
            continue
        n = slug(str(m.get("name", "")))
        if not n or n in seen:
            continue
        try:
            h = min(60.0, max(0.1, float(m.get("height", 1.5))))
        except (TypeError, ValueError):
            h = 1.5
        seen.add(n)
        models.append({"name": n, "what": str(m.get("what", n))[:240], "role": str(m.get("role", "prop"))[:16], "height": round(h, 2)})
    if not models:
        return None
    world = d.get("world") if isinstance(d.get("world"), dict) else {}
    scenery = [slug(str(s)) for s in (world.get("scenery") or [])]
    scenery = [s for s in scenery if s in seen] or [m["name"] for m in models if m["role"] == "scenery"]
    return {"palette": pal, "models": models[:hi], "world": {"setting": str(world.get("setting", ""))[:80], "scenery": scenery[:4]}}


# ── 1b. casting for a template ─────────────────────────────────────────────────
CAST_SYSTEM = ("You cast a game made from a template. The template ships generic models; the brief asks for specific "
               "characters and things. You decide which template models must be replaced so the game shows what the brief "
               "describes. Reply with one JSON object only.")
CAST_PROMPT = """Game brief:
{brief}

The template's model files (names say what they are): {assets}

Pick at most {n} of these files whose look must change to match the brief: the player character first, then enemies or
hazards the brief names, then pickups, then props and landmarks the brief names (a sawmill, a castle gate, a windmill,
a chest). Never pick ground, blocks, path or platform tiles, and do not pick a file whose generic look already fits. For each, describe the replacement
the way the brief imagines it (species, outfit, colours, silhouette).
JSON: {{"palette": {{"primary":"#hex","secondary":"#hex","accent":"#hex","dark":"#hex","light":"#hex"}},
"cast": [{{"asset": "<one of the file names>", "name": "snake_case", "what": "one sentence: what it is and looks like",
"role": "player|enemy|pickup|goal|vehicle|prop", "height": 1.0}}]}}"""


def cast_plan(brief: str, assets: list, ask: Ask = _ask, n: int = 7) -> Optional[Dict[str, Any]]:
    """Which template models to replace with shop models, as a plan run() accepts plus `cast` {asset: model name}."""
    d = _json(ask(CAST_SYSTEM, CAST_PROMPT.format(brief=brief.strip()[:3000], assets=", ".join(assets[:80]), n=n), (), 2500))
    if not d:
        return None
    pal = {k: v for k, v in (d.get("palette") or {}).items() if isinstance(v, str) and _HEX.match(v)}
    models, cast, seen = [], {}, set()
    for c in d.get("cast") or []:
        if not isinstance(c, dict) or c.get("asset") not in assets:
            continue
        nm = slug(str(c.get("name", "")))
        if not nm or nm in seen:
            continue
        if str(c.get("role", "")).lower() in ("prop", "goal", "scenery"):
            continue        # measured: shop-made buildings and props replacing polished template pieces lower the score
        try:
            h = min(20.0, max(0.1, float(c.get("height", 1.0))))
        except (TypeError, ValueError):
            h = 1.0
        seen.add(nm)
        models.append({"name": nm, "what": str(c.get("what", nm))[:240], "role": str(c.get("role", "prop"))[:16], "height": round(h, 2)})
        cast[c["asset"]] = nm
    if not models:
        return None
    return {"palette": pal, "models": models[:n], "world": {"setting": "", "scenery": []}, "cast": cast}


def inject_cast(units_dir: Path, cast: Dict[str, str]) -> bool:
    """Name the cast for the template runtime (Assets.model reads window.PROSPER_CAST), ahead of every module script."""
    index = Path(units_dir) / "index.html"
    if not cast or not index.is_file():
        return False
    html = index.read_text(encoding="utf-8", errors="replace")
    tag = "<script>window.PROSPER_CAST = " + json.dumps(cast) + ";</script>"
    html = re.sub(r"<script>window\.PROSPER_CAST = .*?;</script>\s*", "", html)
    m = re.search(r"<script\b[^>]*type=\"module\"[^>]*>", html)
    if not m:
        return False
    index.write_text(html[:m.start()] + tag + "\n  " + html[m.start():], encoding="utf-8")
    return True


# ── 2. one model ──────────────────────────────────────────────────────────────
KIT = Path(__file__).with_name("kit.js")   # prepended to every factory: `const K = __kit(THREE)`

MAKE_SYSTEM = ("You are a low-poly 3D modeller who writes three.js. You build ONE object from primitives so that its "
               "silhouette is recognisable at a glance. Reply with one ```js code block and nothing else.")
MAKE_RULES = """Write exactly this module, nothing else (no imports: THREE is passed in):

export default function make(THREE, opts) {{
  const group = new THREE.Group();
  // ...
  return group;
}}

Rules:
- Start from the kit: `const K = __kit(THREE);` is available (do not define it). For a creature or person, begin with
  one archetype and tune it, then add the details that make it THIS thing:
    K.quadruped({{ size, length, legs, bulk, head, snout, ears: 'pointy'|'round'|'floppy'|'none', tail: 'bushy'|'thin'|'stub'|'none', color, belly, dark, paws, tailTip }})
    K.biped({{ height, build, head (1.4 = chibi), skin, outfit, pants, boots, hair, armor, gloves, sleeves, hat: 'none'|'cap'|'helmet'|'hood'|'crown', hatColor, plume, tool: 'none'|'sword'|'gun'|'axe'|'staff', toolColor, accent, cape, backpack }})
    K.bug({{ size, legs: 6|8, color, under, accent, mandibles }})   K.fish({{ size, bulk, color, belly, dorsal, teeth, cute }})
  Each returns a Group with userData.parts already set (head, legs, arms, tail): keep them, add to them, return the group.
  Smooth parts for anything else: K.blob(rx, ry, rz, color, [x,y,z]), K.limb([x,y,z], [x,y,z], r0, r1, color),
  K.chain(points, r0, r1, color) for tails/horns/tentacles, K.lathe([[r, y], ...], color) for round objects (coins, barrels,
  towers, bottles, mushrooms), K.cone, K.cyl, K.box, K.eyes(headRadius), K.mat(hex, {{ rough, metal, glow }}).
  A machine or building uses K.box/K.cyl/K.lathe with bevel-like layering (a slightly larger, darker plate behind each panel).
- {lo_parts} to {hi_parts} meshes (an archetype already counts for many). Never one box, sphere or cylinder standing for the whole thing. Build the parts a person would name: {hint}
- Shape first. Taper, tilt and overlap parts so it does not look like stacked boxes: CylinderGeometry with different top and bottom radius for limbs, trunks and necks; ConeGeometry, SphereGeometry and CapsuleGeometry with few segments (5 to 8) for organic parts; a thin box rotated for a roof slope; scale a sphere to make an oval body. Give it one or two details that make the thing unmistakable (ears and a snout, a chimney and a door, a propeller, a handle).
- Real proportions, total height about {height} units, feet or base resting on y = 0, centred on x = 0 and z = 0, front facing +Z.
- Materials: K.mat(hex) (smooth, roughness about 0.6), colours from this palette or close shades of it: {palette}. Use the accent only on a small part. No textures, no loaders, no emissive on large parts, no transparency unless it is glass.
- Create each material once and reuse it. No Math.random (use fixed numbers), no DOM, no async, no animation loop.
- A part that should move in the game (head, arms, legs, wheels, propeller, door, jaw) goes in its own THREE.Group placed at the joint, and is listed in `group.userData.parts = {{ name: thatGroup, ... }}` so the game can rotate it.
- Set `castShadow = true` on the meshes."""
MAKE_PROMPT = "Model: {name}. {what}\nIt is in this game: {brief}\n\n" + MAKE_RULES
REVISE_PROMPT = ("Here is your model of: {name}. {what}\nThe picture shows it from the front three-quarter view (left) and from the side (right).\n"
                 "A reviewer scored it {score}/10 as a recognisable {name} and listed these defects:\n{defects}\n\n"
                 "Fix them. Keep what works. Your current code:\n```js\n{code}\n```\n\n" + MAKE_RULES)
_HINTS = {
    "player": "torso, head, two arms, two legs, hands or feet, hair or a hat, and the tool it uses.",
    "enemy": "body, head with a face feature (eyes, snout, horns or jaw), limbs or wheels, and one threatening detail.",
    "vehicle": "body, cabin or cockpit with a window, wheels or wings or rotors, lights, and a bumper or tail.",
    "goal": "walls, a sloped roof, a door, a window, and a chimney, sign or flag.",
    "pickup": "the item itself with its real shape, a base or ring, and one small accent-coloured detail.",
    "scenery": "the main mass in two or three stacked or overlapping pieces of different size and shade, and a base or trunk.",
    "prop": "the main body, its legs or base, its top, and two small details.",
}
_CODE = re.compile(r"```(?:js|javascript)?\s*\n(.*?)```", re.S)


def _code(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    m = _CODE.findall(text)
    code = (max(m, key=len) if m else text).strip()
    if "export default function make" not in code:
        return None
    if re.search(r"^\s*import\s", code, re.M) or "require(" in code or "fetch(" in code or "document." in code:
        return None                                    # a factory builds geometry; it does not load or touch the page
    return code + "\n"


def _palette_line(pal: Dict[str, str]) -> str:
    return ", ".join(f"{k} {v}" for k, v in pal.items()) or "choose five colours that fit the game"


def _rules(m: Dict[str, Any], pal: Dict[str, str]) -> Dict[str, Any]:
    small = m["role"] in ("pickup", "scenery", "prop")
    return {"lo_parts": 5 if small else 9, "hi_parts": 16 if small else 26, "hint": _HINTS.get(m["role"], _HINTS["prop"]),
            "height": m["height"], "palette": _palette_line(pal)}


def write_model(m: Dict[str, Any], brief: str, pal: Dict[str, str], ask: Ask = _ask) -> Optional[str]:
    return _code(ask(MAKE_SYSTEM, MAKE_PROMPT.format(name=m["name"].replace("_", " "), what=m["what"], brief=brief.strip()[:600],
                                                     **_rules(m, pal)), (), 6000))


# ── 3. render and look ────────────────────────────────────────────────────────
def render(work: Path) -> Dict[str, Dict[str, Any]]:
    """Render every factory in work/models. Returns name -> the render record ({ok, meshes, size, error...})."""
    try:
        from conductor import godot_play as _gp
        env = _gp._node_env()
    except Exception:
        env = dict(os.environ)
    try:
        subprocess.run(["node", str(RENDER), str(work)], capture_output=True, text=True, timeout=240, env=env)
        return {r["name"]: r for r in json.loads((work / "render.json").read_text(encoding="utf-8"))}
    except (subprocess.TimeoutExpired, OSError, ValueError):
        return {}


LOOK_SYSTEM = ("You review low-poly 3D models for a small game. You are shown one model from two angles. Be strict and concrete. "
               "Reply with one JSON object only.")
LOOK_PROMPT = ('The model is meant to be: {name}. {what}\nLeft: front three-quarter view. Right: side view.\n'
               'Score 0-10 how clearly it reads as that thing to a player who is not told what it is (10 = unmistakable and well '
               'proportioned, 5 = you can guess, 2 = a pile of boxes). List up to 4 concrete defects a modeller can fix: missing or '
               'misplaced parts, wrong proportions, parts floating or not touching, colours that hide the shape. '
               'JSON: {{"score": n, "defects": ["..."]}}')


def look(m: Dict[str, Any], shot: Path, ask: Ask = _ask) -> Optional[Dict[str, Any]]:
    d = _json(ask(LOOK_SYSTEM, LOOK_PROMPT.format(name=m["name"].replace("_", " "), what=m["what"]), [str(shot)], 1500))
    if not d:
        return None
    try:
        score = max(0.0, min(10.0, float(d.get("score"))))
    except (TypeError, ValueError):
        return None
    return {"score": score, "defects": [str(x)[:200] for x in (d.get("defects") or [])][:4]}


def _structural(rec: Dict[str, Any], m: Dict[str, Any]) -> List[str]:
    """Defects the render itself shows, no model needed."""
    out = []
    if rec.get("meshes", 0) < 4:
        out.append(f"only {rec.get('meshes', 0)} mesh(es): build it from at least 6 parts")
    if rec.get("colours", 0) < 2:
        out.append("one colour only: use at least three shades so the parts read")
    geos = set(rec.get("geometries") or [])
    if geos and geos <= {"BoxGeometry"} and m["role"] not in ("goal", "prop"):
        out.append("every part is a box: use tapered cylinders, cones, spheres and capsules for organic parts")
    return out


# ── the whole job ─────────────────────────────────────────────────────────────
def run(brief: str, project_dir: Path, ask: Ask = _ask, render_fn: Callable[[Path], Dict[str, Dict[str, Any]]] = render,
        workers: int = 4, preset: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Plan, make, look, revise once. Writes <project>/model_shop/{plan.json, models/*.js, shots/*.png, manifest.json}
    and returns the manifest ({palette, world, models: [{name, what, role, height, score, parts}]}), or None."""
    if not enabled():
        return None
    work = shop_dir(project_dir)
    if (work / "manifest.json").is_file():              # a resumed or repaired build keeps its models
        try:
            return json.loads((work / "manifest.json").read_text(encoding="utf-8"))
        except ValueError:
            pass
    p = preset or plan(brief, ask)
    if not p:
        return None
    (work / "models").mkdir(parents=True, exist_ok=True)
    (work / "plan.json").write_text(json.dumps(p, indent=1), encoding="utf-8")
    pal, by_name = p["palette"], {m["name"]: m for m in p["models"]}

    def first(m):
        return m["name"], write_model(m, brief, pal, ask)
    with ThreadPoolExecutor(workers) as ex:
        codes = {n: c for n, c in ex.map(first, p["models"]) if c}
    for n, c in codes.items():
        (work / "models" / f"{n}.js").write_text(KIT.read_text(encoding="utf-8") + "\n" + c, encoding="utf-8")
    recs = render_fn(work) if codes else {}

    def review(n):
        rec, m = recs.get(n) or {}, by_name[n]
        if not rec.get("ok"):
            return n, {"score": 0.0, "defects": [f"the code failed: {rec.get('error', 'did not render')}"], "failed": True}
        v = look(m, work / "shots" / f"{n}.png", ask) or {"score": None, "defects": []}
        v["defects"] = _structural(rec, m) + v["defects"]
        return n, v
    with ThreadPoolExecutor(workers) as ex:
        views = dict(ex.map(review, list(codes)))

    # one revision for what failed or reads poorly; the first version is kept when the second is not better
    again = [n for n, v in views.items() if v.get("failed") or (v["score"] is not None and v["score"] < PASS_SCORE) or len(v["defects"]) >= 3]
    if again:
        keep = work / "v1"
        keep.mkdir(exist_ok=True)

        def second(n):
            m, v = by_name[n], views[n]
            shot = work / "shots" / f"{n}.png"
            prompt = REVISE_PROMPT.format(name=m["name"].replace("_", " "), what=m["what"], score=v["score"] if v["score"] is not None else "?",
                                          defects="\n".join("- " + d for d in v["defects"]) or "- it does not read clearly", code=codes[n],
                                          **_rules(m, pal))
            return n, _code(ask(MAKE_SYSTEM, prompt, [str(shot)] if shot.is_file() and not v.get("failed") else (), 6000))
        with ThreadPoolExecutor(workers) as ex:
            new = {n: c for n, c in ex.map(second, again) if c}
        for n, c in new.items():
            shutil.copy(work / "models" / f"{n}.js", keep / f"{n}.js")
            if (work / "shots" / f"{n}.png").is_file():
                shutil.copy(work / "shots" / f"{n}.png", keep / f"{n}.png")
            (work / "models" / f"{n}.js").write_text(KIT.read_text(encoding="utf-8") + "\n" + c, encoding="utf-8")
        if new:
            recs2 = render_fn(work)

            def review2(n):
                rec, m = recs2.get(n) or {}, by_name[n]
                if not rec.get("ok"):
                    return n, None
                v = look(m, work / "shots" / f"{n}.png", ask) or {"score": None, "defects": []}
                v["defects"] = _structural(rec, m) + v["defects"]
                return n, v
            with ThreadPoolExecutor(workers) as ex:
                views2 = dict(ex.map(review2, list(new)))
            for n in new:
                v2, v1 = views2.get(n), views[n]
                better = v2 is not None and (v1.get("failed") or v1["score"] is None or v2["score"] is None or v2["score"] >= v1["score"])
                if better:
                    views[n], recs[n], codes[n] = {**v2, "revised": True}, recs2[n], new[n]
                else:                                                # put the first version back
                    shutil.copy(keep / f"{n}.js", work / "models" / f"{n}.js")
                    if (keep / f"{n}.png").is_file():
                        shutil.copy(keep / f"{n}.png", work / "shots" / f"{n}.png")

    models = []
    for m in p["models"]:
        n = m["name"]
        rec, v = recs.get(n) or {}, views.get(n) or {}
        if n not in codes or not rec.get("ok") or v.get("failed"):
            (work / "models" / f"{n}.js").unlink(missing_ok=True)      # never ship a factory that did not render
            continue
        models.append({**m, "score": v.get("score"), "revised": bool(v.get("revised")), "meshes": rec.get("meshes"),
                       "parts": rec.get("parts") or [], "defects": v.get("defects") or []})
    manifest = {"palette": pal, "world": p["world"], "models": models}
    manifest["world"]["scenery"] = [s for s in p["world"]["scenery"] if any(m["name"] == s for m in models)]
    (work / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


# ── 4. into the build ─────────────────────────────────────────────────────────
def manifest(project_dir: Path) -> Optional[Dict[str, Any]]:
    try:
        return json.loads((shop_dir(project_dir) / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


_TAG = '<script type="module" src="./prosper/models.js"></script>'


def inject(units_dir: Path, project_dir: Optional[Path] = None) -> bool:
    """Copy the shop's models into <units>/prosper/ and load them ahead of the game's own module, so
    `ProsperModels` exists before any unit code runs. Idempotent; called every time the page is (re)made."""
    units_dir = Path(units_dir)
    man = manifest(project_dir or units_dir.parent)
    index = units_dir / "index.html"
    src = shop_dir(project_dir or units_dir.parent) / "models"
    dst = units_dir / "prosper" / "models"
    carried = dst / "manifest.json"
    if not man and carried.is_file():
        # a copy of the build away from its project (the repair agent's working copy): the models travel with the units.
        # Without this the copy's page lost ProsperModels and its gate could not see which models the game uses.
        try:
            man, src = json.loads(carried.read_text(encoding="utf-8")), dst
        except (OSError, ValueError):
            man = None
    if not man or not man.get("models") or not index.is_file():
        return False
    dst.mkdir(parents=True, exist_ok=True)
    names = [m["name"] for m in man["models"] if (src / f"{m['name']}.js").is_file()]
    if src != dst:
        for n in names:
            shutil.copy(src / f"{n}.js", dst / f"{n}.js")
        carried.write_text(json.dumps(man), encoding="utf-8")
    meta = {m["name"]: {"height": m["height"], "role": m["role"]} for m in man["models"] if m["name"] in names}
    head = "".join(f"import m{i} from './models/{n}.js';\n" for i, n in enumerate(names))
    table = "const FACTORIES = {" + ", ".join(f"{json.dumps(n)}: m{i}" for i, n in enumerate(names)) + "};\n"
    cfg = f"const META = {json.dumps(meta)};\nconst WORLD = {json.dumps(man.get('world') or {})};\nconst PALETTE = {json.dumps(man.get('palette') or {})};\n"
    (units_dir / "prosper" / "models.js").write_text(head + table + cfg + RUNTIME.read_text(encoding="utf-8"), encoding="utf-8")
    if man.get("cast"):
        inject_cast(units_dir, man["cast"])
    html = index.read_text(encoding="utf-8", errors="replace")
    if _TAG in html:
        return True
    m = re.search(r'<script\b[^>]*type="module"[^>]*>', html)
    if not m:
        return False
    index.write_text(html[:m.start()] + _TAG + "\n  " + html[m.start():], encoding="utf-8")
    return True


def contract(project_dir: Optional[Path]) -> str:
    """What a three.js unit is told about the shop's models and palette. Empty when there is nothing."""
    man = manifest(project_dir) if project_dir else None
    if not man:
        return ""
    out = ""
    pal = man.get("palette") or {}
    if pal:
        out += ("- PALETTE of this game (every unit uses these, so the parts agree): " + _palette_line(pal) +
                ". Shades of them are fine; `accent` is only for what the player must notice.\n")
    ms = man.get("models") or []
    if ms:
        lines = []
        for m in ms:
            parts = f"; moving parts in `.userData.parts`: {', '.join(m['parts'][:8])}" if m.get("parts") else ""
            lines.append(f"    '{m['name']}' ({m['role']}, {m['height']} high): {m['what']}{parts}")
        out += ("- READY-MADE MODELS. The pipeline already modelled these and loads them before your code:\n" + "\n".join(lines) + "\n"
                "  Get one with `const g = (window as any).ProsperModels.make('name')` (plain JS: `window.ProsperModels.make('name')`): a new "
                "THREE.Group each call, base on y = 0, centred, front facing +Z, shadows on, at the height listed; pass `{ height: n }` for "
                "another size. It never throws (an unknown name gives a placeholder). USE THESE for those objects and do not build your own "
                "version from primitives; add the returned group to your own object, mark it `userData.body = true` where the contract asks, "
                "and animate the listed parts by rotating them (`g.userData.parts.legL.rotation.x = Math.sin(t * 10) * 0.6`). "
                "Scenery models are placed around the world by the pipeline; put some inside the play area too where they belong.\n")
    return out
