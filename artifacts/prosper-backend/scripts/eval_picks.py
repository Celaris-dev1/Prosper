#!/usr/bin/env python3
"""Check model picks against the harness, and the guard to use at run time.

    python scripts/eval_picks.py generated.jsonl      # lines: {"project": "...", "prompt_meta": {...}, "generated": "<model answer>"} (see below)

guard(answer_text, platform, genre, scale) -> (pick_dict, ok, reason). The harness stays the authority: a model answer that is not
valid JSON, names a template that is not in the catalogue, or invents an add-on is replaced by the harness's own pick (find_build_skill
and addons.select) and the reason is logged. Use the same guard wherever the 2B model's pick is consumed.
"""
from __future__ import annotations
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor import build_skills as bs                      # noqa: E402
from conductor.addons import select                           # noqa: E402
from conductor.game_families import family_of                # noqa: E402


def harness_pick(platform, genre, scale, description=""):
    sk = bs.find_build_skill(platform, genre, scale)
    if sk is None: return None
    slug = Path(sk.template_dir).name; fam = family_of(sk.genre or genre, "")
    return {"template": slug, "use": "start_from", "family": fam, "size": scale,
            "addons": [{"id": x["id"], "options": x.get("opts") or {}} for x in select(fam, scale, description, slug)]}


def guard(text, platform, genre, scale, description=""):
    ref = harness_pick(platform, genre, scale, description)
    try: p = json.loads(text[text.index("{"): text.rindex("}") + 1])
    except Exception: return ref, False, "not valid JSON"
    bs.ensure_seed_skills(); reg = bs._registry(); reg._ensure()
    slugs = {Path(s.template_dir).name for s in reg._skills if s.task_type == bs.TASK_TYPE and s.template_dir}
    if p.get("template") not in slugs: return ref, False, f"template {p.get('template')!r} is not in the catalogue"
    if not str(p.get("template", "")).startswith(bs.normalize_platform(platform) + "__"): return ref, False, "template is for another engine"
    valid = {x["id"] for x in (ref or {}).get("addons", [])}
    bad = [a.get("id") for a in p.get("addons", []) if a.get("id") not in valid]
    if bad and ref and p.get("template") == ref["template"]: return ref, False, f"unknown add-ons {bad}"
    return p, True, "ok"


def main():
    n = ok = same = 0
    for line in open(sys.argv[1]):
        r = json.loads(line); m = r.get("prompt_meta") or {}
        pick, good, why = guard(r["generated"], m.get("platform", ""), m.get("genre", ""), m.get("scale", "medium"))
        n += 1; ok += good
        try: same += good and pick.get("template") == json.loads(r["reference"])["template"]
        except Exception: pass
    print(f"{n} answers: {ok} valid ({100*ok/max(n,1):.0f}%), {same} choose the harness's template ({100*same/max(n,1):.0f}%)")


if __name__ == "__main__":
    main()
