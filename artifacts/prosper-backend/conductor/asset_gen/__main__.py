"""python -m conductor.asset_gen <command>

    list                                         every backend, its model licence, whether the policy allows it and whether it is installed
    check [--policy P]                           exit 1 when no backend of some kind can run
    verify [BACKEND]                             re-read the model licence from the Hub and compare it with the declared one
    image "prompt" --to DIR --name N [--backend B] [--seed S]
    sprite "prompt" --to DIR --name N [--max-side PX]   transparent PNG cut out from a plain background
    mesh  "prompt" --to DIR --name N [--image FILE] [--seed S] [--resolution R]
    audit DIR [--policy P]                       the generated records under DIR must still pass the licence policy
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from conductor import asset_gen
from conductor.asset_gen import provenance, registry


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m conductor.asset_gen")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("check"); p.add_argument("--policy", default="commercial")
    p = sub.add_parser("verify"); p.add_argument("backend", nargs="?")
    p = sub.add_parser("image"); p.add_argument("prompt"); p.add_argument("--to", required=True); p.add_argument("--name", required=True)
    p.add_argument("--backend"); p.add_argument("--seed", type=int, default=1); p.add_argument("--policy", default="commercial")
    p = sub.add_parser("sprite"); p.add_argument("prompt"); p.add_argument("--to", required=True); p.add_argument("--name", required=True)
    p.add_argument("--backend"); p.add_argument("--seed", type=int, default=1); p.add_argument("--max-side", type=int); p.add_argument("--policy", default="commercial")
    p = sub.add_parser("mesh"); p.add_argument("prompt"); p.add_argument("--to", required=True); p.add_argument("--name", required=True)
    p.add_argument("--image"); p.add_argument("--seed", type=int, default=1); p.add_argument("--resolution", type=int, default=160); p.add_argument("--policy", default="commercial")
    p = sub.add_parser("audit"); p.add_argument("dir"); p.add_argument("--policy", default="commercial")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for k, b in registry.BACKENDS.items():
            u, v = registry.usable(k), registry.available(k) if registry.BACKENDS[k]["module"] else {"ok": False, "missing": ["-"]}
            print(f"{k:10s} {b['kind']:5s} {b['license']:22s} policy={'ok ' if u['ok'] else 'NO '} installed={'yes' if v['ok'] else 'no ':3s} ~{b['seconds']}s  {b['repo']}" + ("" if u["ok"] else f"  [{u['reason'][:70]}]"))
        return 0
    if a.cmd == "check":
        bad = [k for k in ("image", "mesh") if not registry.choose(k, a.policy)]
        print("usable:", {k: registry.choose(k, a.policy) for k in ("image", "mesh")})
        return 1 if bad else 0
    if a.cmd == "verify":
        for k in ([a.backend] if a.backend else [x for x, b in registry.BACKENDS.items() if b["module"]]):
            print(json.dumps(registry.verify_online(k)))
        return 0
    if a.cmd == "audit":
        r = provenance.audit(Path(a.dir), a.policy); print(json.dumps(r, indent=2)); return 0 if r["ok"] else 1
    try:
        if a.cmd == "image":
            r = asset_gen.generate_image(a.prompt, Path(a.to), a.name, backend=a.backend, seed=a.seed, policy=a.policy)
        elif a.cmd == "sprite":
            r = asset_gen.generate_sprite(a.prompt, Path(a.to), a.name, backend=a.backend, seed=a.seed, policy=a.policy, max_side=a.max_side, subdir="portraits" if "portrait" in a.name else "images")
        else:
            r = asset_gen.generate_mesh(a.prompt, Path(a.to), a.name, seed=a.seed, policy=a.policy, from_image=Path(a.image) if a.image else None, resolution=a.resolution)
    except asset_gen.Refused as e:
        print("refused:", e); return 3
    print(json.dumps({k: v for k, v in r.items() if k != "record"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
