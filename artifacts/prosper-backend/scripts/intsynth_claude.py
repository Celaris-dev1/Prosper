#!/usr/bin/env python3
"""File-based version of intsynth_gen.py for agents that write the answers themselves (no API key, no shell calls to a model).

  python scripts/intsynth_claude.py prep    --contexts ctx.jsonl.gz --out DIR [--samples 5] [--limit 3] [--skip-done OTHER_DIR]
  python scripts/intsynth_claude.py check   DIR NAME          # gate one answer file; prints OK or the problems
  python scripts/intsynth_claude.py collect DIR --model claude-haiku-5-5

prep writes DIR/prompts/<project>__<k>.txt (the exact system+user prompt intsynth_gen would send) and DIR/ctx/<project>.json.
An agent reads a prompt, writes its answer to DIR/answers/<project>__<k>.txt (file blocks only), runs `check`, and if it fails writes ONE
corrected answer to DIR/answers/<project>__<k>.fixed.txt. collect runs the same gate over every answer and writes integration_unit.jsonl
(passed first time) and integration_fix.jsonl (failed, then fixed), tagged with meta.model, deduplicated by content hash.
"""
from __future__ import annotations
import argparse, gzip, hashlib, json, random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intsynth_lib import gate                       # noqa: E402
from intsynth_gen import STYLES, build_prompt, strip_fences   # noqa: E402


def load_ctx(d: Path, project: str) -> dict:
    return json.loads((d / "ctx" / f"{project}.json").read_text())


def cmd_prep(a):
    out = Path(a.out); (out / "prompts").mkdir(parents=True, exist_ok=True); (out / "answers").mkdir(exist_ok=True); (out / "ctx").mkdir(exist_ok=True)
    ctxs = [json.loads(l) for l in gzip.open(a.contexts, "rt")]
    if a.limit: ctxs = ctxs[a.skip: a.skip + a.limit]
    for c in ctxs:
        (out / "ctx" / f"{c['project']}.json").write_text(json.dumps(c))
        for k in range(a.samples):
            system, user = build_prompt(c, STYLES[(k + a.style_offset) % len(STYLES)])
            (out / "prompts" / f"{c['project']}__{k}.txt").write_text(f"{system}\n\n=====\n\n{user}\n")
    print(len(ctxs), "contexts,", len(ctxs) * a.samples, "prompts ->", out / "prompts")


def check_one(d: Path, name: str):
    project = name.split("__")[0]; c = load_ctx(d, project)
    txt = strip_fences((d / "answers" / f"{name}.txt").read_text())
    return gate(txt, c["dep_files"], units=[u["unit"] for u in c["deps"]])


def cmd_check(a):
    ok, problems = check_one(Path(a.dir), a.name)
    print("OK" if ok else "FAILED:\n" + "\n".join(f"- {p}" for p in problems[:12]))


def cmd_collect(a):
    d = Path(a.dir); seen, n_ok, n_fix, n_bad = set(), 0, 0, 0
    with open(d / "integration_unit.jsonl", "w") as fo, open(d / "integration_fix.jsonl", "w") as ff:
        for pf in sorted((d / "prompts").glob("*.txt")):
            name = pf.stem; project, k = name.split("__"); c = load_ctx(d, project); k = int(k)
            ans = d / "answers" / f"{name}.txt"
            if not ans.exists(): continue
            system, user = build_prompt(c, STYLES[k % len(STYLES)])      # same style the prompt file used (style_offset 0)
            ptxt = pf.read_text(); sysu = ptxt.split("\n\n=====\n\n", 1)
            system, user = sysu[0], sysu[1].rstrip("\n")
            units = [u["unit"] for u in c["deps"]]
            gen = strip_fences(ans.read_text()); ok, problems = gate(gen, c["dep_files"], units=units)
            meta = {"type": "integration_unit", "source": "intsynth_claude", "project": project, "unit": "integration_pass", "genre": c.get("genre"),
                    "platform": c.get("platform"), "quality": "verified", "model": a.model}
            h = hashlib.sha1(re.sub(r"\s+", " ", gen).encode()).hexdigest()
            if ok:
                if h in seen: continue
                seen.add(h); n_ok += 1
                fo.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}, {"role": "assistant", "content": gen}], "meta": meta}) + "\n")
                continue
            fx = d / "answers" / f"{name}.fixed.txt"
            if not fx.exists(): n_bad += 1; continue
            fixed = strip_fences(fx.read_text()); ok2, _ = gate(fixed, c["dep_files"], units=units)
            if not ok2: n_bad += 1; continue
            fix_user = (user + "\n\nYour previous attempt is below. It FAILED the import check with these problems:\n" + "\n".join(f"- {p}" for p in problems[:12])
                        + "\n\nPrevious attempt:\n" + gen + "\n\nWrite the corrected integration unit. Output the full set of file blocks again.")
            n_fix += 1
            ff.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": fix_user}, {"role": "assistant", "content": fixed}],
                                 "meta": {**meta, "type": "integration_fix", "problems": problems[:12]}}) + "\n")
    print(f"first-try verified {n_ok}, fixed {n_fix}, failed {n_bad}")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("--contexts", required=True); p.add_argument("--out", required=True); p.add_argument("--samples", type=int, default=5)
    p.add_argument("--limit", type=int, default=0); p.add_argument("--skip", type=int, default=0); p.add_argument("--style-offset", type=int, default=0); p.set_defaults(f=cmd_prep)
    p = sp.add_parser("check"); p.add_argument("dir"); p.add_argument("name"); p.set_defaults(f=cmd_check)
    p = sp.add_parser("collect"); p.add_argument("dir"); p.add_argument("--model", default="claude-haiku-5-5"); p.set_defaults(f=cmd_collect)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
