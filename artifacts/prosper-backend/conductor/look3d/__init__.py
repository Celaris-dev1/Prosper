"""Template-grade lighting for three.js builds the LLM path writes.

inject(units_dir, brief) writes prosper/look-boost.js, prosper/three-look.js and prosper/look.json (a look picked
from the brief), then points the import map's 'three' at three-look.js, whose WebGLRenderer wraps whatever 'three'
resolved to before (the play-gate probe, or three itself, which moves to 'three-real'). Idempotent.
PROSPER_LOOK_BOOST=0 turns it off (for a before/after baseline).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

_SRC = Path(__file__).with_name("look-boost.js")
_MAP_RE = re.compile(r'(<script type="importmap">)(.*?)(</script>)', re.S)

# first match wins; order puts the specific settings ahead of the broad ones
_WORDS = [
    # not the bare word "space": "hold Space to chop" is a key, and it turned a forest game's sky black
    ("space", ("outer space", "deep space", "in space", "into space", "through space", "space station", "space ship", "spaceship",
               "spacecraft", "space trad", "space shoot", "space battle", "space combat", "space fight", "space rac", "space explor",
               "space game", "space adventure", "space pirate", "space min", "space cargo", "galaxy", "asteroid", "orbit", "planet",
               "starship", "nebula", "cosmic")),
    ("neon", ("neon", "cyber", "synthwave", "retrowave", "tron", "arcade city")),
    ("snow", ("snow", "ice", "frozen", "arctic", "winter", "glacier", "tundra")),
    ("desert", ("desert", "sand", "dune", "canyon", "mesa", "wasteland", "egypt")),
    ("night", ("night", "midnight", "moon", "haunted", "horror", "zombie", "dungeon", "cave", "crypt")),
    ("dusk", ("dusk", "sunset", "evening", "twilight", "autumn")),
    ("noir", ("noir", "black and white", "black-and-white", "monochrome", "detective")),
    ("pastel", ("pastel", "cute", "kawaii", "cosy", "cozy", "candy")),
    ("overcast", ("storm", "rain", "fog", "mist", "industrial", "war")),
]


def enabled() -> bool:
    return os.environ.get("PROSPER_LOOK_BOOST", "1") != "0"


# What the model is told about looks when it writes a three.js build from scratch. The card replaced one line ("emissive
# materials with bloom, a gradient sky, fog, coloured lights ...") that asked for effects before shape; on DeepSeek-V4.1-Flash
# that line gave primitive scenes with a burnt-out bloom, and the card gave authored models, a layered world and a themed HUD
# (Docs/3D-VISUALS-RESEARCH.md). PROSPER_ART_CARD=0 puts the old line back, for a before/after baseline.
_OLD_LOOK_LINE = ("- Make it look good: emissive materials with bloom, a gradient sky, fog, coloured lights, "
                  "particle bursts on hits, camera shake. Flat default-grey meshes are a defect.\n")


def art_card() -> str:
    if os.environ.get("PROSPER_ART_CARD", "1") == "0":
        return _OLD_LOOK_LINE
    try:
        return Path(__file__).with_name("art_card.md").read_text(encoding="utf-8").rstrip() + "\n"
    except OSError:
        return _OLD_LOOK_LINE


def pick(brief: str) -> str:
    low = (brief or "").lower()
    for name, words in _WORDS:
        # a short word must be the whole word ("war" is not "warm"; "caves" and "snowy" still count)
        if any(re.search(rf"\b{re.escape(w)}" + (r"(?:s|y)?\b" if len(w) <= 4 else ""), low) for w in words):
            return name
    return "day"


def inject(units_dir: Path, brief: str = "") -> bool:
    if not enabled():
        return False
    units_dir = Path(units_dir)
    index = units_dir / "index.html"
    if not index.is_file() or (units_dir / "runtime" / "Look.js").is_file():
        return False                     # no page yet, or a template build that owns its look
    html = index.read_text(encoding="utf-8", errors="replace")
    if "importmap" not in html or "three" not in html:
        return False
    m = _MAP_RE.search(html)
    if not m:
        return False
    try:
        imap = json.loads(m.group(2))
    except ValueError:
        return False
    imports = imap.setdefault("imports", {})
    cur = imports.get("three", "")
    if not cur:
        return False
    dst = units_dir / "prosper"
    dst.mkdir(exist_ok=True)
    if cur != "./prosper/three-look.js":
        if "three-real" in imports and cur.startswith("./"):
            base = "./" + cur[len("./prosper/"):] if cur.startswith("./prosper/") else "../" + cur[2:]
        else:
            imports["three-real"] = cur
            base = "three-real"
        imports["three"] = "./prosper/three-look.js"
        (dst / "three-look.js").write_text(
            _SRC.with_name("three-look.js").read_text(encoding="utf-8").replace("__BASE__", base), encoding="utf-8")
        html = html[:m.start(2)] + "\n" + json.dumps(imap, indent=2) + "\n" + html[m.end(2):]
        index.write_text(html, encoding="utf-8")
    (dst / "look-boost.js").write_text(_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    look = dst / "look.json"
    if not look.is_file():
        look.write_text(json.dumps({"look": pick(brief)}), encoding="utf-8")
    return True
