"""Judge lighting variants on one built game without rebuilding it (uses window.PROSPER_LOOK_OVERRIDE via AA_LOOK).

    python scripts/aa/look_search.py <units_dir> --brief "..." --out DIR
"""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aa_eval

VARIANTS = {
    "base": None,
    "golden": {"sun": ["#ffb36b", 3.6, [-1, 0.45, 0.35]], "hemi": ["#7fb6ff", "#8a5a3a", 0.75], "fog": ["#f2b48a", 0.004], "exposure": 1.0,
               "grade": {"saturation": 1.3, "contrast": 1.18, "vignette": 0.35}},
    "crisp_day": {"sun": ["#fff1d8", 3.8, [-0.6, 0.9, 0.4]], "hemi": ["#6aa8ff", "#5a6a3a", 0.6], "fog": ["#a8d4ff", 0.003], "exposure": 1.05,
                  "grade": {"saturation": 1.25, "contrast": 1.2, "vignette": 0.3}},
    "dusk": {"sun": ["#ff7a59", 3.0, [-1, 0.3, 0.2]], "hemi": ["#5a5ad0", "#4a2a3a", 0.9], "fog": ["#6a4a7a", 0.008], "exposure": 1.1,
             "grade": {"saturation": 1.2, "contrast": 1.2, "vignette": 0.4}},
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("units"); ap.add_argument("--brief", default="a 3D game"); ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    for name, L in VARIANTS.items():
        if a.only and name not in a.only.split(","):
            continue
        if L: os.environ["AA_LOOK"] = json.dumps(L)
        else: os.environ.pop("AA_LOOK", None)
        r = aa_eval.evaluate(Path(a.units), a.brief, Path(a.out) / name)
        print(name, r.get("score"), r.get("cats"), flush=True)
