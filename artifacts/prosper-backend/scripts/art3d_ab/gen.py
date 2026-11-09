"""A/B/C of how a three.js game is asked for: A the contract with the old look line, B the contract with the art card, C the runtime starter,
D the art card plus the model shop (palette and ready-made models; the look boost and ground clutter are applied when staged).

    RIVER_KEYS=... python scripts/art3d_ab/gen.py deepseek-ai/DeepSeek-V4.1-Flash,zai-org/GLM-5.3-Flash A,B,C
    python scripts/art3d_ab/stage.py && node scripts/art3d_ab/capture.cjs /tmp/art3d_ab/runs/<run>

BRIEF=brief2.txt PRE=b2- picks the second brief. Results: Docs/3D-VISUALS-RESEARCH.md.
"""
import json, sys, time, re, itertools, urllib.request, concurrent.futures as cf
from pathlib import Path
X = Path(__file__).parent; P = X / "prompts"
import os
KEYS = [k for k in os.environ.get("RIVER_KEYS", "").replace(",", " ").split() if k]          # never in a file in the repo
if not KEYS: raise SystemExit("set RIVER_KEYS (space or comma separated)")
OUT = Path(os.environ.get("ART3D_OUT", "/tmp/art3d_ab"))
kc = itertools.cycle(KEYS)
BRIEF = os.environ.get("BRIEF", "brief.txt"); PRE = os.environ.get("PRE", "")
sys.path.insert(0, str(X.parents[1]))
from conductor import look3d
brief, card = (P / BRIEF).read_text(), (P / "runtime_card.md").read_text()
art = look3d.art_card()
os.environ["PROSPER_ART_CARD"] = "0"; old_line = look3d.art_card(); os.environ.pop("PROSPER_ART_CARD")
# the production three.js contract, with the old look line (arm A) or the art card (arm B) in its place
import ast
_b = (X.parents[1] / "conductor/builder.py").read_text()
_i = _b.index('"\\n\\nTHREE.JS 3D CONTRACT'); _j = _b.index("\n        )\n", _i)
_contract = lambda look: ast.literal_eval("(" + _b[_i:_j].replace("+ _look3d_art_card() + _model_shop_contract(workspace_root, project_id) +", repr(look)) + ")").strip() + "\n"
# arm D: the art card plus the model shop's palette and ready-made models (made once per brief under OUT/shop/<PRE>)
from conductor import model_shop
SHOP = OUT / "shop" / (PRE or "b1")
def _shop_contract():
    man = model_shop.run(brief, SHOP)
    return model_shop.contract(SHOP).replace("(window as any).ProsperModels.make('name')` (plain JS: `window.ProsperModels.make('name')`)", "window.ProsperModels.make('name')`") if man else ""
RAW = ("You are a senior three.js game programmer. Write the whole game as ONE ES module, main.js, loaded by a page that has "
       "an import map for 'three' and 'three/addons/'. No other files, no external URLs, no assets to download: build everything in code. "
       "Reply with the complete file in one ```js code block and nothing else. Do not leave TODOs or stubs.\n\n")
ARMS = {
  "A": RAW + _contract(old_line),
  "B": RAW + _contract(art),
  "D": (lambda: RAW + _contract(art + _shop_contract())) if "D" in (sys.argv[2] if len(sys.argv) > 2 else "") else None,
  "C": ("You are a senior three.js game programmer. Write ONE ES module, main.js, on top of the Prosper 3D runtime described below. "
        "No other files, no external URLs. Reply with the complete file in one ```js code block and nothing else. Do not leave TODOs or stubs.\n\n" + card),
}
def call(model, system, user, tries=4):
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "max_tokens": 24000, "temperature": 0.4}
    if "GLM" in model: body.update(reasoning_effort="low", max_tokens=60000)
    err = None
    for _ in range(tries):
        req = urllib.request.Request("https://api.river.ai/v1/chat/completions", json.dumps(body).encode(),
              {"Authorization": "Bearer " + next(kc), "Content-Type": "application/json"})
        try:
            t = time.time(); d = json.load(urllib.request.urlopen(req, timeout=900))
            return d["choices"][0]["message"].get("content") or "", d.get("usage", {}), round(time.time() - t)
        except Exception as e:
            err = f"{type(e).__name__}: {getattr(e, 'code', '')} {str(e)[:200]}"
            try: err += " " + e.read().decode()[:300]
            except Exception: pass
            time.sleep(4)
    return None, {"error": err}, 0
def job(model, arm):
    tag = re.sub(r"[^a-z0-9]+", "-", model.split("/")[-1].lower()).strip("-")
    out = OUT / "runs" / f"{PRE}{tag}__{arm}"; out.mkdir(parents=True, exist_ok=True)
    if (out / "main.js").exists(): return f"{out.name}: cached"
    system = ARMS[arm]() if callable(ARMS[arm]) else ARMS[arm]
    txt, usage, secs = call(model, system, "Build this game:\n\n" + brief)
    if txt is None: (out / "error.txt").write_text(json.dumps(usage)); return f"{out.name}: FAILED {usage}"
    (out / "raw.txt").write_text(txt)
    m = re.findall(r"```(?:js|javascript)?\n(.*?)```", txt, re.S)
    code = max(m, key=len) if m else txt
    (out / "main.js").write_text(code); (out / "meta.json").write_text(json.dumps({"model": model, "arm": arm, "usage": usage, "secs": secs, "lines": code.count("\n") + 1}))
    return f"{out.name}: {code.count(chr(10)) + 1} lines, {secs}s, {usage.get('completion_tokens')} out tokens"
if __name__ == "__main__":
    models = sys.argv[1].split(","); arms = sys.argv[2].split(",")
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda a: job(*a), [(m, a) for m in models for a in arms]): print(r, flush=True)
