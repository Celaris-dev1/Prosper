"""python -m conductor.packs <command>

    list [--kind K] [--engine E]    every pack with version, verification level, license summary
    validate                        schema, dependencies, drift, version bumps (exit 1 on any problem)
    migrate [--dry-run]             write/refresh pack.json for every pack
    licenses [ID] [--policy P]      license audit (all packs, or one); exit 1 when blocked
    resolve ID                      dependency order for one pack
    knobs ID                        customisation knobs for one pack
    regress [ID ...] [--static] [--engine E] [--jobs N]
                                    static checks, or the real play gate on each template (records the result)
    history [ID]                    past regression runs
    baseline [ID ...]               (re)record the screenshot look baseline of 3D templates from a fresh play run
    vendor TEMPLATE_ID              copy the three.js runtime pack into a template as runtime/ (records its hash)
    export ID --to DIR              copy a pack and the packs it requires (dependencies first) into DIR
    smoke [ID ...]                  boot every Node service of the pack, ask each one question, check it survives (PROSPER_PACK_SOURCES)
    keygen --out DIR                create the Ed25519 pack-signing key pair
    sign [ID ...] --key PRIVATE.pem   sign packs (writes the signature block into pack.json)
    verify [ID ...] [--pub PUBLIC.pem]  verify signatures and that the files still match what was signed
    index --out FILE [--key PRIVATE.pem] [--verified-only]  the store index (signed when a key is given)
    install DIR [--tier T] [--require-signed] [--pub PUBLIC.pem] [--to PACKS_DIR]   install a pack only if signature, tier, licence and dependencies all check out
    docs [ID ...] [--out DIR]       generate a README per template from its manifest (knobs, controls, add-ons, credits, verification)
    skills [--out DIR]              agent skills: one per game family and one per Node service pack, generated from the catalogue
    celaris REPO [--write]          carve the Celaris repo into service and module packs (writes REPO/packs/*)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import licenses, manifest as mf, registry


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m conductor.packs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("--kind"); p.add_argument("--engine")
    sub.add_parser("validate")
    p = sub.add_parser("migrate"); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("licenses"); p.add_argument("id", nargs="?"); p.add_argument("--policy", default="commercial")
    p = sub.add_parser("resolve"); p.add_argument("id")
    p = sub.add_parser("knobs"); p.add_argument("id")
    p = sub.add_parser("regress"); p.add_argument("ids", nargs="*"); p.add_argument("--static", action="store_true")
    p.add_argument("--engine"); p.add_argument("--jobs", type=int, default=1)
    p = sub.add_parser("history"); p.add_argument("id", nargs="?")
    p = sub.add_parser("baseline"); p.add_argument("ids", nargs="*")
    p = sub.add_parser("vendor"); p.add_argument("id")
    p = sub.add_parser("export"); p.add_argument("id"); p.add_argument("--to", required=True)
    p = sub.add_parser("smoke"); p.add_argument("ids", nargs="*")
    p = sub.add_parser("keygen"); p.add_argument("--out", required=True)
    p = sub.add_parser("sign"); p.add_argument("ids", nargs="*"); p.add_argument("--key", required=True)
    p = sub.add_parser("verify"); p.add_argument("ids", nargs="*"); p.add_argument("--pub")
    p = sub.add_parser("index"); p.add_argument("--out", required=True); p.add_argument("--key"); p.add_argument("--verified-only", action="store_true")
    p = sub.add_parser("install"); p.add_argument("dir"); p.add_argument("--tier"); p.add_argument("--require-signed", action="store_true"); p.add_argument("--pub"); p.add_argument("--to")
    p = sub.add_parser("docs"); p.add_argument("ids", nargs="*"); p.add_argument("--out")
    p = sub.add_parser("skills"); p.add_argument("--out")
    p = sub.add_parser("celaris"); p.add_argument("repo"); p.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "migrate":
        lines = registry.migrate(write=not a.dry_run)
        print("\n".join(lines) or "nothing to do")
        return 0
    if a.cmd == "vendor":
        from . import registry as _r
        print(_r.vendor(a.id))
        return 0
    if a.cmd == "export":
        from . import registry as _r
        res = _r.export(a.id, a.to)
        print(" -> ".join(res["order"]), f"\n{res['files']} files in {res['out']}")
        return 0
    if a.cmd == "smoke":
        from . import smoke as _sm
        rows = _sm.smoke_all(a.ids or None)
        for r in rows:
            print(f"{r['verdict']:14s} {r['id']:30s} {r.get('seconds', 0):6.1f}s  {r.get('detail', '')[:200]}")
            for sv in r.get("services", []):
                print(f"   {sv['verdict']:14s} {sv['service']:24s} {sv.get('ports', '')} {sv.get('answered', '')}" + (f"  {sv.get('detail', '')[:160]}" if sv['verdict'] != 'boots' else ""))
        return 1 if any(r["verdict"] not in ("boots", "skipped") for r in rows) else 0
    if a.cmd == "install":
        from . import install as _in, signing as _sg
        r = _in.install(Path(a.dir), user_tier=a.tier, require_signed=a.require_signed, public_key=_sg.load_public(a.pub) if a.pub else None, dest_root=Path(a.to) if a.to else None)
        print(("installed " + r["id"] + " " + r["version"] + (" (unchanged)" if r.get("unchanged") else "") + " -> " + r["path"]) if r["ok"] else "REFUSED: " + r["reason"])
        return 0 if r["ok"] else 1
    if a.cmd == "docs":
        from . import docs as _dc
        files = _dc.write_all(a.ids or None, Path(a.out) if a.out else None)
        print(f"{len(files)} template docs written to {files[0].parent if files else '-'}")
        return 0
    if a.cmd == "skills":
        from . import skills as _sk
        w = _sk.write_all(Path(a.out) if a.out else None)
        print(f"{len(w['family'])} family skills and {len(w['service'])} service skills written")
        return 0
    if a.cmd == "keygen":
        from . import signing as _sg
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        priv, pub = _sg.keygen()
        (out / "pack_signing_private.pem").write_bytes(priv); os.chmod(out / "pack_signing_private.pem", 0o600)
        (out / "pack_signing_public.pem").write_bytes(pub)
        print(f"key {_sg.key_id(pub)}: keep {out}/pack_signing_private.pem secret; ship {out}/pack_signing_public.pem as conductor/packs/pack_signing_public.pem")
        return 0
    if a.cmd in ("sign", "verify", "index"):
        from . import signing as _sg, store as _st
        entries = registry.discover(); packs = registry.primary(entries)
        ids = [i for i in sorted(packs) if not a.ids or i in a.ids] if a.cmd != "index" else sorted(packs)
        if a.cmd == "sign":
            priv = Path(a.key).read_bytes()
            for pid in ids:
                for en in entries[pid]:
                    if not (en.dir / mf.MANIFEST).is_file():
                        continue
                    cur = registry.refresh(en, bump=False)
                    cur["signature"] = _sg.sign(cur, priv)
                    mf.write(en.dir, cur)
                print("signed", pid, packs[pid]["version"])
            return 0
        if a.cmd == "verify":
            pub = _sg.load_public(a.pub) if a.pub is None or Path(a.pub).is_file() else None
            bad = 0
            for pid in ids:
                en = entries[pid][0]
                r = _sg.verify(mf.read(en.dir) if (en.dir / mf.MANIFEST).is_file() else en.manifest, pub, actual_hash=registry.hash_of(en)["hash"])
                print(("ok   " if r["ok"] else "FAIL ") + f"{pid:34s} {r['reason']}"); bad += 0 if r["ok"] else 1
            return 1 if bad else 0
        priv = Path(a.key).read_bytes() if a.key else None
        from . import changelog as _cl
        logs = {i: _cl.for_pack(entries[i][0].dir) for i in ids}
        idx = _st.build_index([mf.read(entries[i][0].dir) if (entries[i][0].dir / mf.MANIFEST).is_file() else packs[i] for i in ids], priv, only_verified=a.verified_only, changelogs=logs)
        Path(a.out).write_text(json.dumps(idx, indent=2), encoding="utf-8")
        print(f"{idx['count']} packs in {a.out}" + (" (signed)" if priv else " (unsigned)"))
        return 0
    if a.cmd == "celaris":
        from . import celaris
        packs = celaris.carve(a.repo, a.write)
        for pid, m in sorted(packs.items()):
            sv = m["service"]
            print(f"{pid:28s} {m['kind']:8s} v{m['version']} {sv.get('lines', 0):6d}L  requires: "
                  + (", ".join(r["id"].split(".", 1)[1] for r in m["requires"]) or "-")
                  + ("  | recommends: " + ", ".join(r["id"].split(".", 1)[1] for r in m["recommends"]) if m["recommends"] else ""))
        return 0
    if a.cmd == "history":
        from . import regress
        for r in regress.history(a.id):
            print(f"{time.strftime('%F %T', time.localtime(r['at']))} {r['id']:36s} v{r['version']:7s} {r['verdict']:14s} {r['seconds']:6.1f}s {r['detail'][:70]}")
        return 0
    if a.cmd == "baseline":
        from . import regress
        os.environ["PROSPER_UPDATE_BASELINES"] = "1"
        res = regress.play_all(a.ids or None, "threejs", 1)
        for r in res:
            print(f"{r['verdict']:14} {r['id']}")
        return 0 if all(r["verdict"] == "playable" for r in res) else 1
    if a.cmd == "regress":
        from . import regress
        if a.static:
            r = regress.static(a.ids or None)
            for pid, ps in sorted(regress.static_node(a.ids or None).items()):
                r["new"].setdefault(pid, []).extend(ps)
            for pid, ps in sorted(r["new"].items()):
                print("NEW", pid)
                for x in ps:
                    print("   -", x)
            for pid, ps in sorted(r["known"].items()):
                print("known", pid, "-", "; ".join(ps)[:120])
            for pid, ks in sorted(r["stale_known"].items()):
                print("STALE known issue (remove from known_issues.json):", pid, ks)
            return 1 if (r["new"] or r["stale_known"]) else 0
        res = regress.play_all(a.ids or None, a.engine, a.jobs)
        for r in res:
            print(f"{r['verdict']:14s} {r['id']:36s} v{r.get('version', '-')} {r.get('seconds', 0)}s {r.get('detail', '')[:90]}")
        return 1 if any(r["verdict"] not in ("playable", "skipped") for r in res) else 0
    entries = registry.discover()
    packs = registry.primary(entries)
    if a.cmd == "list":
        for pid in sorted(packs):
            m = packs[pid]
            if (a.kind and m["kind"] != a.kind) or (a.engine and m["engine"] != a.engine):
                continue
            v = m.get("verified") or {}
            lic = ",".join((m.get("license") or {}).get("assets") or []) or "-"
            f = m.get("failing")
            flag = f" FAILING:{f['verdict']}" if f and f.get("hash") == registry.hash_of(entries[pid][0])["hash"] else ""
            print(f"{pid:42s} {m['kind']:8s} {m['engine']:7s} v{m['version']:7s} {v.get('level', 'none'):9s} {lic}{flag}")
        return 0
    if a.cmd == "validate":
        bad = registry.validate_all()
        for pid, probs in sorted(bad.items()):
            print(pid)
            for x in probs:
                print("   -", x)
        print(f"{len(packs)} packs, {len(bad)} with problems")
        return 1 if bad else 0
    if a.cmd == "licenses":
        rc = 0
        for pid in ([a.id] if a.id else sorted(packs)):
            if pid not in entries:
                print("no such pack:", pid)
                return 2
            e = entries[pid][0]
            r = licenses.audit(e.content, a.policy)
            flag = "ok " if r["ok"] else "BAD"
            print(f"{flag} {pid:42s} {','.join(r['licenses']) or '-':40s} files={r['files']} uncovered={len(r['uncovered'])}")
            for b in r["blocked"]:
                print("      blocked:", b["license"], "-", b["reason"])
            for u in r["uncovered"][:3]:
                print("      no record:", u)
            for w in r["warnings"]:
                print("      warn:", w)
            rc = rc or (0 if r["ok"] else 1)
        return rc
    if a.cmd == "resolve":
        r = mf.resolve(a.id, packs)
        print(" -> ".join(r["order"]))
        for x in r["problems"]:
            print("   problem:", x)
        return 1 if r["problems"] else 0
    if a.cmd == "knobs":
        for k in packs[a.id].get("knobs", []):
            print(k)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
