#!/usr/bin/env python3
"""Pre-launch benchmark for the closed beta (#27).

  python scripts/prelaunch_bench.py providers [--levels 1,4,8,16]    each provider, one at a time, under rising concurrency (needs the .env keys; calls cost tokens)
  python scripts/prelaunch_bench.py builds    [--specs scripts/bench_specs.json]   submit every spec at once to a running server, wait, print per-build results
  python scripts/prelaunch_bench.py report [--users 100 --builds-per-user 2 --peak 0.15]   read the LLM usage log and project what a beta of that size needs

The server must run with PROSPER_LLM_USAGE_LOG=<file> (default /workspace/llm_usage.jsonl here) so every provider attempt is recorded with the build that caused it.
Numbers are measurements of one host and one moment; they say what the providers did today, not what they promise.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
LOG = os.getenv("PROSPER_LLM_USAGE_LOG", "/workspace/llm_usage.jsonl")
API = os.getenv("PROSPER_API", "http://127.0.0.1:8000")

PROMPT = ("Write one TypeScript module, systems/track/Track.ts, for a 3D racing game using three.js: a Track class that builds a closed loop from 12 control points "
          "with a CatmullRomCurve3, exposes a 'sample(t)' returning position and tangent, builds a road mesh with two lane lines, places 8 checkpoints evenly, and "
          "has 'nearestCheckpoint(position)'. Include types and brief comments. Return only the code.")


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))] if xs else 0.0


# ── providers ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
async def one_call(fn, key, base_url, model, max_tokens=6000, effort=None):
    t0 = time.time()
    try:
        content, tokens = await fn(key=key, base_url=base_url, model=model, messages=[{"role": "user", "content": PROMPT}], temperature=0.3, max_tokens=max_tokens,
                                   json_mode=False, timeout=120, reasoning_effort=effort)
        dt = time.time() - t0
        return {"ok": True, "seconds": dt, "chars": len(content), "tokens": tokens, "tps": (len(content) / 4) / dt if dt else 0}
    except Exception as e:
        return {"ok": False, "seconds": time.time() - t0, "error": f"{type(e).__name__}: {str(e)[:100]}"}


async def bench_providers(levels, only="", max_tokens=8192):
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    from core import cost_router, llm
    attempts = cost_router.build_attempt_list("code", 0.0, 1500)
    print(f"providers in order: {[(a[0], a[2]) for a in attempts]}\n")
    out = []
    for provider, base_url, model, keys in attempts:
        if not keys or (only and provider != only):
            continue
        for n in levels:
            t0 = time.time()
            res = await asyncio.gather(*[one_call(llm._try_call, keys[i % len(keys)], base_url, model, max_tokens, llm._reasoning_effort_for(provider)) for i in range(n)])   # same reasoning setting as the pipeline
            wall = time.time() - t0
            ok = [r for r in res if r["ok"]]
            errs = {}
            for r in res:
                if not r["ok"]:
                    errs[r["error"][:70]] = errs.get(r["error"][:70], 0) + 1
            row = {"provider": provider, "model": model, "concurrency": n, "ok": len(ok), "failed": n - len(ok), "wall_s": round(wall, 1),
                   "p50_s": round(statistics.median([r["seconds"] for r in ok]), 1) if ok else None, "p95_s": round(pct([r["seconds"] for r in ok], 95), 1) if ok else None,
                   "tok_per_s_each": round(statistics.median([r["tps"] for r in ok]), 1) if ok else None, "errors": errs}
            out.append(row)
            print(json.dumps(row), flush=True)
            if len(ok) == 0 and n >= 4:                       # a provider that fails everything at this level will not do better higher up
                break
    Path(f"/workspace/bench_providers{'_' + only if only else ''}.json").write_text(json.dumps(out, indent=1))


# ── builds ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def api(method, path, body=None, timeout=60):
    secret = Path("/tmp/prosper_secret").read_text().strip() if Path("/tmp/prosper_secret").exists() else os.getenv("PROSPER_SECRET_KEY", "")
    req = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None, {"X-Prosper-Secret": secret, "Content-Type": "application/json"}, method=method)
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def run_builds(specs_file, wait_s, pick=""):
    specs = json.loads(Path(specs_file).read_text())
    if pick:
        specs = [specs[int(i)] for i in pick.split(",")]
    ids = {}
    t0 = time.time()
    for s in specs:
        r = api("POST", "/api/conductor/start", s, timeout=600)
        ids[r["project_id"]] = {"title": s["title"], "platform": s["platform"], "genre": s["genre"], "submitted": time.time()}
        print("submitted", r["project_id"], s["title"], flush=True)
    Path(f"/workspace/bench_builds{'_' + pick.replace(',', '') if pick else ''}.json").write_text(json.dumps(ids, indent=1))
    done = {}
    while time.time() - t0 < wait_s and len(done) < len(ids):
        time.sleep(30)
        for pid in ids:
            if pid in done:
                continue
            try:
                st = api("GET", f"/api/conductor/status/{pid}")
            except Exception:
                continue
            states = [u["status"] for u in st["units"]]
            if states and all(x in ("approved", "failed", "error", "awaiting_review") for x in states):
                done[pid] = {"seconds": round(time.time() - ids[pid]["submitted"]), "units": len(states), "approved": states.count("approved")}
                print("finished", pid, done[pid], flush=True)
    print(json.dumps({"finished": len(done), "of": len(ids), "wall_s": round(time.time() - t0)}))


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def report(users, builds_per_user, peak_share):
    rows = [json.loads(x) for x in Path(LOG).read_text().splitlines() if x.strip()] if Path(LOG).exists() else []
    if not rows:
        print("no usage log yet:", LOG); return
    by_build, by_prov = {}, {}
    for r in rows:
        by_build.setdefault(r.get("build") or "(none)", []).append(r)
        by_prov.setdefault(r["provider"] + ":" + r["model"], []).append(r)
    print("## Per provider")
    for k, v in sorted(by_prov.items()):
        ok = [r for r in v if r["ok"]]
        errs = {}
        for r in v:
            if not r["ok"]:
                key = (r.get("error") or ("partial reply" if r.get("partial") else "?"))[:60]
                errs[key] = errs.get(key, 0) + 1
        print(f"- {k}: {len(v)} attempts, {len(ok)} ok ({100 * len(ok) // max(1, len(v))}%), p50 {pct([r['seconds'] for r in ok], 50):.0f}s p95 {pct([r['seconds'] for r in ok], 95):.0f}s, "
              f"{sum(r.get('tokens') or 0 for r in ok)} tokens, {sum(r.get('out_chars') or 0 for r in ok)} output chars; failures: {errs or 'none'}")
    print("\n## Per build")
    per = []
    for b, v in sorted(by_build.items()):
        ok = [r for r in v if r["ok"]]
        span = max(r["ts"] for r in v) - min(r["ts"] - r["seconds"] for r in v)
        toks = sum(r.get("tokens") or 0 for r in ok) or sum(r.get("out_chars") or 0 for r in ok) // 4 + sum((r.get("prompt_chars") or 0) // 4 for r in ok)
        per.append((b, len(v), len(ok), toks, span))
        print(f"- {b}: {len(v)} attempts ({len(ok)} ok), ~{toks} tokens, {span / 60:.1f} min between first and last call")
    real = [p for p in per if p[0] != "(none)" and p[2] > 0]
    if real:
        avg_calls = statistics.mean(p[2] for p in real); avg_tok = statistics.mean(p[3] for p in real); avg_min = statistics.mean(p[4] for p in real) / 60
        total_builds = users * builds_per_user
        peak = max(1, round(users * peak_share))
        print(f"\n## Projection for {users} testers x {builds_per_user} builds each ({total_builds} builds)")
        print(f"- one build: ~{avg_calls:.0f} successful LLM calls, ~{avg_tok:,.0f} tokens, ~{avg_min:.0f} min of provider time (measured under today's concurrency)")
        print(f"- total: ~{total_builds * avg_tok / 1e6:.1f}M tokens over the beta")
        print(f"- peak: if {peak_share:.0%} of testers build at the same moment that is {peak} builds at once = ~{peak * avg_calls / max(avg_min, 1):.0f} calls/min across the providers")
        print("- multiply tokens by your provider's price per token for the cost; this script does not know it")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("providers"); p.add_argument("--levels", default="1,4,8,16"); p.add_argument("--only", default=""); p.add_argument("--max-tokens", type=int, default=8192)   # the pipeline's "code" mode cap
    b = sub.add_parser("builds"); b.add_argument("--specs", default=str(ROOT / "scripts" / "bench_specs.json")); b.add_argument("--wait", type=int, default=3600); b.add_argument("--pick", default="", help="comma list of spec indexes, e.g. 0,1,4,6")
    r = sub.add_parser("report"); r.add_argument("--users", type=int, default=100); r.add_argument("--builds-per-user", type=float, default=2); r.add_argument("--peak", type=float, default=0.15)
    a = ap.parse_args()
    if a.cmd == "providers":
        asyncio.run(bench_providers([int(x) for x in a.levels.split(",")], a.only, a.max_tokens))
    elif a.cmd == "builds":
        run_builds(a.specs, a.wait, a.pick)
    else:
        report(a.users, a.builds_per_user, a.peak)
