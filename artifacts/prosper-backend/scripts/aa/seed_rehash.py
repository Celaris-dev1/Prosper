#!/usr/bin/env python3
"""Refresh a seed's content hash (pack.json content.hash and verified.hash) and bump its seed_version after an edit.

  python scripts/aa/seed_rehash.py conductor/skill_seeds/threejs__skyislands_3d__small
"""
import hashlib
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
p = json.loads((d / "pack.json").read_text())
h = hashlib.sha256()
for f in sorted((d / "units").rglob("*")):
    if f.is_file():
        h.update(f.relative_to(d / "units").as_posix().encode())
        h.update(f.read_bytes())
p["content"]["hash"] = h.hexdigest()
if isinstance(p.get("verified"), dict) and p["verified"]:
    p["verified"]["hash"] = h.hexdigest()
(d / "pack.json").write_text(json.dumps(p, indent=2))
k = json.loads((d / "SKILL.json").read_text())
k["seed_version"] = int(k.get("seed_version", 1)) + 1
(d / "SKILL.json").write_text(json.dumps(k, indent=2))
print(h.hexdigest()[:12], "seed_version", k["seed_version"])
