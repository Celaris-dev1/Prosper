"""Stage one run as a servable folder. A/B: the production raw-build wiring (three -> probe + look kit). C: the runtime starter."""
import json, shutil, sys
from pathlib import Path
import os
X = Path(os.environ.get("ART3D_OUT", "/tmp/art3d_ab")); B = Path(__file__).resolve().parents[2]; WT = B / "core/web_templates"
SEED = B / "conductor/skill_seeds/threejs__platformer_3d__small/units"
def stage(run: Path):
    arm = run.name.split("__")[-1][0]; site = run / "site"
    if site.exists(): shutil.rmtree(site)
    (site / "prosper").mkdir(parents=True)
    shutil.copytree(WT / "three", site / "prosper/three")
    shutil.copy(run / "main.js", site / "main.js")
    if arm == "C":
        imports = {"three": "./prosper/three/three.module.min.js", "three/addons/": "./prosper/three/addons/"}
        shutil.copytree(SEED / "runtime", site / "runtime"); shutil.copy(SEED / "prosper/prosper-probe.js", site / "prosper/prosper-probe.js")
        shutil.copytree(SEED / "asset_manifest", site / "asset_manifest")
    else:
        for f in ("three-probe.js", "prosper-probe.js", "look-kit.js", "prosper-assets.js"): shutil.copy(WT / f, site / "prosper" / f)
        imports = {"three": "./prosper/three-probe.js", "three-real": "./prosper/three/three.module.min.js", "three/addons/": "./prosper/three/addons/",
                   "three/examples/jsm/": "./prosper/three/addons/", "prosper/assets": "./prosper/prosper-assets.js"}
    (site / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><link rel="icon" href="data:,"><title>game</title>\n<script type="importmap">'
        + json.dumps({"imports": imports}) + '</script></head><body style="margin:0"><script type="module" src="./main.js"></script></body></html>')
    if arm == "D" or (arm in "AB" and os.environ.get("ART3D_BOOST") == "1"):          # what the pipeline adds after the merge
        sys.path.insert(0, str(B))
        from conductor import look3d, model_shop
        pre = run.name.split("deepseek")[0].split("glm")[0].split("kimi")[0].rstrip("-") if "__" in run.name else ""
        look3d.inject(site, (B / "scripts/art3d_ab/prompts" / ("brief2.txt" if pre == "b2" else "brief.txt")).read_text())
        if arm == "D":
            model_shop.inject(site, X / "shop" / (pre or "b1"))
for r in sorted((X / "runs").iterdir()):
    if (r / "main.js").exists() and (len(sys.argv) < 2 or sys.argv[1] in r.name): stage(r); print("staged", r.name)
