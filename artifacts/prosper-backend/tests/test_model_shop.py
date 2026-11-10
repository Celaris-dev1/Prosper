import json
from pathlib import Path

from conductor import look3d, model_shop as ms

PLAN = {"palette": {"primary": "#4a7c59", "ground": "#3f7a3a", "accent": "#ff6b35", "bad": "red"},
        "models": [{"name": "Lumber Jack", "what": "a lumberjack with an axe", "role": "player", "height": 1.8},
                   {"name": "bear", "what": "a brown bear", "role": "enemy", "height": 1.5},
                   {"name": "pine_tree", "what": "a pine", "role": "scenery", "height": 5},
                   {"name": "bear", "what": "duplicate", "role": "enemy", "height": 1}],
        "world": {"setting": "forest clearing", "scenery": ["pine tree", "castle"]}}
GOOD = "```js\nexport default function make(THREE, opts) {\n  const group = new THREE.Group();\n  return group;\n}\n```"


def _ask(script):
    """A fake provider: answers by what the prompt asks for, and records the calls."""
    calls = []

    def ask(system, prompt, images=(), max_tokens=0):
        calls.append((system, prompt, list(images)))
        for key, reply in script:
            if key in system or key in prompt:
                return reply(prompt, images) if callable(reply) else reply
        return None
    ask.calls = calls
    return ask


def _render_ok(broken=()):
    def render(work):
        out = {}
        for f in (work / "models").glob("*.js"):
            (work / "shots").mkdir(exist_ok=True)
            (work / "shots" / f"{f.stem}.png").write_bytes(b"\x89PNG")
            out[f.stem] = ({"name": f.stem, "ok": False, "error": "boom"} if f.stem in broken else
                           {"name": f.stem, "ok": True, "meshes": 12, "colours": 4, "geometries": ["CylinderGeometry"], "parts": ["head"]})
        return out
    return render


def test_plan_is_cleaned():
    p = ms.plan("a forest game", _ask([("art director", json.dumps(PLAN))]))
    assert [m["name"] for m in p["models"]] == ["lumber_jack", "bear", "pine_tree"]          # slugged, duplicate dropped
    assert "bad" not in p["palette"] and p["palette"]["accent"] == "#ff6b35"                 # only real hex colours
    assert p["world"]["scenery"] == ["pine_tree"]                                            # only models that exist
    assert ms.plan("x", _ask([("art director", "no json here")])) is None


def test_code_must_be_a_plain_factory():
    assert ms._code(GOOD).startswith("export default function make")
    assert ms._code("```js\nimport * as THREE from 'three';\nexport default function make(THREE){}\n```") is None
    assert ms._code("```js\nexport default function make(THREE){ fetch('x'); }\n```") is None
    assert ms._code("function build() {}") is None


def test_run_makes_reviews_and_revises_once(tmp_path):
    scores = {"lumber jack": [4, 8], "bear": [9], "pine tree": [5, 3]}             # second look: better, n/a, worse

    def look(prompt, images):
        name = next(n for n in scores if f"meant to be: {n}" in prompt)
        return json.dumps({"score": scores[name].pop(0), "defects": ["arms float"]})
    ask = _ask([("art director", json.dumps(PLAN)), ("You review", look), ("low-poly 3D modeller", GOOD)])
    man = ms.run("a forest game", tmp_path, ask=ask, render_fn=_render_ok())
    by = {m["name"]: m for m in man["models"]}
    assert by["lumber_jack"]["score"] == 8 and by["lumber_jack"]["revised"]         # the better revision is kept
    assert by["bear"]["score"] == 9 and not by["bear"]["revised"]                   # good first time: no second call
    assert by["pine_tree"]["score"] == 5 and not by["pine_tree"]["revised"]         # the worse revision is thrown away
    revisions = [c for c in ask.calls if "A reviewer scored it" in c[1]]
    assert len(revisions) == 2 and all(c[2] for c in revisions)                     # each revision is shown its picture
    assert ms.run("a forest game", tmp_path, ask=_ask([]), render_fn=_render_ok()) == man      # a rerun reuses the manifest


def test_a_model_that_does_not_render_is_left_out(tmp_path):
    ask = _ask([("art director", json.dumps(PLAN)), ("You review", json.dumps({"score": 9, "defects": []})), ("low-poly 3D modeller", GOOD)])
    man = ms.run("a forest game", tmp_path, ask=ask, render_fn=_render_ok(broken=("bear",)))
    assert "bear" not in [m["name"] for m in man["models"]]
    assert not (tmp_path / "model_shop/models/bear.js").exists()


def test_no_provider_changes_nothing(tmp_path):
    assert ms.run("a forest game", tmp_path, ask=_ask([]), render_fn=_render_ok()) is None
    assert ms.contract(tmp_path) == "" and not ms.inject(tmp_path / "units", tmp_path)


def test_inject_and_contract(tmp_path, monkeypatch):
    ask = _ask([("art director", json.dumps(PLAN)), ("You review", json.dumps({"score": 9, "defects": []})), ("low-poly 3D modeller", GOOD)])
    ms.run("a forest game", tmp_path, ask=ask, render_fn=_render_ok())
    units = tmp_path / "units"
    units.mkdir()
    (units / "index.html").write_text('<html><head><script type="importmap">{}</script>\n<script type="module" src="./main.js"></script></head></html>')
    assert ms.inject(units) and ms.inject(units)                                    # idempotent
    html = (units / "index.html").read_text()
    assert html.count("./prosper/models.js") == 1 and html.index("./prosper/models.js") < html.index("./main.js")
    js = (units / "prosper/models.js").read_text()
    assert "import m0 from './models/lumber_jack.js'" in js and '"pine_tree": m2' in js and "globalThis.ProsperModels" in js
    assert (units / "prosper/models/bear.js").is_file()
    text = ms.contract(tmp_path)
    assert "'bear' (enemy, 1.5 high)" in text and "PALETTE" in text and "#ff6b35" in text and "ProsperModels.make" in text
    from conductor import builder
    assert builder._model_shop_contract(tmp_path.parent, tmp_path.name) == ""       # not a projects/<id> folder: nothing
    monkeypatch.setenv("PROSPER_MODEL_SHOP", "0")
    assert ms.run("another game", tmp_path / "other", ask=ask, render_fn=_render_ok()) is None


def test_look_picker_does_not_read_a_key_as_a_place():
    assert look3d.pick("Hold Space to chop trees in a forest clearing") == "day"
    assert look3d.pick("Space climbs and Shift descends over an orchard") == "day"
    assert look3d.pick("a 3D space trading game between star systems") == "space"
    assert look3d.pick("mine an asteroid") == "space"
    assert look3d.pick("a warm kitchen") == "day" and look3d.pick("war in the trenches") == "overcast"
    assert look3d.pick("explore ice caves") == "snow"


def test_unused_models_names_cast_the_game_never_asked_for():
    from conductor import web3d_play
    ms = {"list": [{"name": "car", "role": "player"}, {"name": "pine", "role": "scenery"}, {"name": "coin", "role": "pickup"}], "used": ["coin"]}
    assert [m["name"] for m in web3d_play.unused_models(ms)] == ["car"]
    assert web3d_play.unused_models(None) == []
    assert web3d_play.unused_models({"list": ms["list"], "used": None}) == []      # an older models.js that does not report use


def test_inject_works_in_a_copy_of_the_units_away_from_the_project(tmp_path):
    """The repair agent gates a copy of units/ with no model_shop beside it: the models must still load there."""
    import shutil
    proj = tmp_path / "p"; shop = proj / "model_shop" / "models"; shop.mkdir(parents=True)
    (shop / "car.js").write_text("export default function make(THREE) { return new THREE.Group(); }\n")
    (proj / "model_shop" / "manifest.json").write_text(json.dumps({"palette": {}, "world": {}, "models": [
        {"name": "car", "what": "a car", "role": "player", "height": 1.4}]}))
    units = proj / "units"; units.mkdir()
    page = '<html><head><script type="module" src="./main.js"></script></head></html>'
    (units / "index.html").write_text(page)
    assert ms.inject(units)
    copy = tmp_path / "repair" / "units"; shutil.copytree(units, copy)
    (copy / "index.html").write_text(page)                      # the merger rewrites the page in the copy
    assert ms.inject(copy)
    assert "prosper/models.js" in (copy / "index.html").read_text()
