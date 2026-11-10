"""Jules, Prosper's post-merge repair agent: make a failed build playable instead of failing it.

When the post-merge play gate fails a browser game, Prosper copies the merged
game to ``projects/<id>/repair/rN/units`` and runs an OpenCode agent on a free
model there. The agent gets the goal, the FULL game spec, the exact gate
evidence, the glue contract, the family's add-on vocabulary and a ``check``
command that runs the real merger + play gate (scripts/repair_check.py). It
edits the game's own sources (mostly glue.ts, sometimes a unit) round after
round for as long as the build needs, within a generous time budget.

Prosper never trusts the agent's word: after every round it re-runs the real
gate on the working copy itself. Generated files (systems.ts, the scenes,
main.ts, add-ons, bundles) are restored if the agent touched them, so it
can't route around the pipeline. Only a copy that passes the gate is copied
back into the build, and every round is logged to ``projects/<id>/repairs.jsonl``
with the diff and the error it fixed — repeated repairs of the same kind are
pipeline bugs to fix at the source.

Configuration (environment):
  PROSPER_REPAIR=0                 disable
  PROSPER_REPAIR_MODEL             OpenCode model id (default xkiro/qwen/qwen3.8-max:free
                                   when an xkiro key is set, else opencode/big-pickle)
  PROSPER_REPAIR_BASE_URL          OpenAI-compatible base URL for the xkiro-style provider
  PROSPER_REPAIR_KEY_VARS          comma list of env var NAMES holding keys (rotated on quota)
  PROSPER_REPAIR_MAX_ROUNDS        default 20
  PROSPER_REPAIR_MAX_MINUTES       total budget, default 360
  PROSPER_REPAIR_ROUND_MINUTES     one agent session, default 90
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import queue
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

BACKEND = Path(__file__).resolve().parent.parent
CHECK = BACKEND / "scripts" / "repair_check.py"
# The interpreter running this server: a hard-coded <backend>/venv does not exist on every install, and the agent's ./check then died
# with exit 127 (Match3 89b7ff5b), so it verified against a mock instead of the real gate. PROSPER_REPAIR_PYTHON overrides.
import shlex
import sys
PY = shlex.quote(os.environ.get("PROSPER_REPAIR_PYTHON") or sys.executable)

# Written by the pipeline, never by the agent (restored if touched).
_GENERATED = re.compile(r"(^|/)(systems\.ts|main\.ts|scenes/[^/]+\.ts|addons/.*)$")
_SKIP_DIRS = {"node_modules", "__pycache__", ".oc", "_failed", "_patch_debug", ".godot"}
_GENERATED_GODOT = re.compile(r"(^|/)scripts/_prosper/")
_SKIP_FILES = {"main.js", "phaser.min.js", "phaser-shim.js", "index.html", "scenes.json",
               ".merge_failed", "__MERGE_MANIFEST__.json"}
_SOURCE_EXT = {".ts", ".js", ".json", ".mjs", ".gd", ".tscn", ".tres", ".godot"}
_DEFAULT_KEY_VARS = ("XKIRO_API_KEY,XKIRO_API_KEY_2,XKIRO_API_KEY_3,XKIRO_API_KEY_4,"
                     "XKIRO_API_KEY_5,XKIRO_API_KEY_6")


_PROVIDERS = {"xkiro": "https://api.xkiro.com/v1", "vyce": "https://vyceai.com/v1",
              "nvidia": "https://integrate.api.nvidia.com/v1", "gwarden": "https://gwarden.su/v1",
              "hcn": "https://api.hcnsec.cn/v1", "tokenmix": "https://api.tokenmix.ai/v1",
              "mistral": "https://api.mistral.ai/v1", "river": "https://api.river.ai/v1", "a2a": "https://api.a2agent.me/v1", "groq": "https://api.groq.com/openai/v1"}


_PIPELINE_DIRS = ("prosper-backend/conductor", "prosper-backend/scripts", "prosper-backend/routes",
                  "prosper-backend/core", "prosper-backend/data", ".env")
_FIXES = BACKEND / "data" / "jules_fixes.jsonl"


def enabled() -> bool:
    return os.environ.get("PROSPER_REPAIR", "1") != "0"


def _keys() -> List[str]:
    names = os.environ.get("PROSPER_REPAIR_KEY_VARS", _DEFAULT_KEY_VARS)
    return [n.strip() for n in names.split(",") if n.strip() and os.environ.get(n.strip())]


_QUOTA_PROBE: Dict[str, Any] = {"at": 0.0, "ok": True}


def _xkiro_has_quota(key: str) -> bool:
    """One-token request to the xkiro model: a spent free quota answers 429. A spent quota made every Jules session hang for the
    whole 4-minute stall window, over and over (Survivors, Breakout Plus, Tower Defense on 2026-10-04). Cached for 5 minutes."""
    if time.time() - _QUOTA_PROBE["at"] < 300:
        return bool(_QUOTA_PROBE["ok"])
    ok = True
    try:
        import httpx
        r = httpx.post(_PROVIDERS["xkiro"] + "/chat/completions", headers={"Authorization": "Bearer " + key}, timeout=20,
                       json={"model": "qwen/qwen3.8-max:free", "max_tokens": 1, "messages": [{"role": "user", "content": "hi"}]})
        ok = r.status_code not in (401, 402, 403, 429)
    except Exception:
        ok = True                 # an unreachable probe is not proof of a spent quota; the stall switch below still protects the run
    _QUOTA_PROBE.update(at=time.time(), ok=ok)
    return ok


def _model(keys: List[str]) -> str:
    m = os.environ.get("PROSPER_REPAIR_MODEL")
    if m:
        return m
    if keys and _xkiro_has_quota(os.environ.get(keys[0], "")):
        return "xkiro/qwen/qwen3.8-max:free"
    return "opencode/big-pickle"


def _opencode_config(model: str) -> Dict[str, Any]:
    cfg: Dict[str, Any] = {
        "$schema": "https://opencode.ai/config.json",
        "model": model,
        "autoupdate": False,
        "share": "disabled",
        # edits stay inside the working copy (cwd); no web access needed
        "permission": {"edit": "allow", "webfetch": "deny", "external_directory": "deny",
                       # The game is the job, not Prosper: two runs spent most of
                       # their time grepping conductor/ and scripts/ (6ac9d2d3, e809757d).
                       "bash": {"*": "allow", **{f"*{d}*": "deny" for d in _PIPELINE_DIRS}},
                       # The repair folder lives inside Prosper's git repo, so opencode
                       # treats the repo as internal: block reads of pipeline code too
                       # (not data/: the repair folder itself is under it).
                       **{t: {"*": "allow", **{f"*{d}*": "deny" for d in _PIPELINE_DIRS
                                                   if d != "prosper-backend/data"}}
                          for t in ("read", "grep", "glob", "list")}},
    }
    prov = model.split("/", 1)[0]
    if prov in _PROVIDERS:
        mid = model.split("/", 1)[1]
        cfg["provider"] = {prov: {
            "npm": "@ai-sdk/openai-compatible", "name": prov,
            "options": {"baseURL": os.environ.get("PROSPER_REPAIR_BASE_URL", _PROVIDERS[prov]),
                        "apiKey": "{env:PROSPER_REPAIR_KEY}"},
            "models": {mid: {"name": mid, "limit": {"context": 262144, "output": 32768},
                             # Unbounded thinking made single steps run 10+ minutes.
                             "options": {"reasoning_effort": os.environ.get("PROSPER_REPAIR_REASONING", "low")}}}}}
    cfg["small_model"] = model
    return cfg


def _fallbacks(model: str) -> List[str]:
    """Models to switch to when the main one stalls without progress. Keyless
    OpenCode Zen free models by default, so a spent or slow provider never
    ends the repair."""
    raw = os.environ.get("PROSPER_REPAIR_FALLBACK_MODELS", "opencode/big-pickle")
    return [m.strip() for m in raw.split(",") if m.strip() and m.strip() != model]


def _snapshot(units: Path) -> Dict[str, str]:
    out = {}
    for p in units.rglob("*"):
        if not p.is_file() or p.name in _SKIP_FILES or p.suffix not in _SOURCE_EXT:
            continue
        rel = p.relative_to(units)
        if any(part in _SKIP_DIRS for part in rel.parts) or "downloaded" in rel.parts:
            continue
        try:
            out[rel.as_posix()] = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            pass
    return out


def _diff(before: Dict[str, str], after: Dict[str, str]) -> tuple:
    changed, chunks = [], []
    for rel in sorted(set(before) | set(after)):
        a, b = before.get(rel), after.get(rel)
        if a == b:
            continue
        changed.append(rel)
        chunks.append("".join(difflib.unified_diff(
            (a or "").splitlines(True), (b or "").splitlines(True), f"a/{rel}", f"b/{rel}", n=2)))
    return changed, "\n".join(chunks)


def _signature(v: Dict[str, Any]) -> str:
    """A short, stable label for the failure (for spotting repeat pipeline bugs)."""
    errs = v.get("console_errors_detail") or v.get("console_errors") or []
    if isinstance(errs, str):
        errs = [errs]
    real = [e for e in errs if "Failed to load resource" not in str(e)]
    head = str(real[0]).splitlines()[0] if real else ""
    head = re.sub(r"https?://\S+", "", head)
    head = re.sub(r"\d+", "N", head)[:160]
    return f"{v.get('verdict')}: {head}".strip()


def _map_stack(work: Path, text: str) -> str:
    """Point at the source: turn `main.js:LINE:COL` frames into the unit .ts
    file and line they came from (esbuild writes `// <path>.ts` above each
    module in the bundle; paths are relative to the merger's temp dir)."""
    bundle = work / "main.js"
    if not bundle.is_file():
        return ""
    try:
        lines = bundle.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return ""
    out, seen = [], set()
    for m in re.finditer(r"main\.js:(\d+):(\d+)", text):
        ln = int(m.group(1))
        if ln in seen or not 0 < ln <= len(lines):
            continue
        seen.add(ln)
        src = None
        for i in range(ln - 1, -1, -1):
            c = re.match(r"^// (\S+\.(?:ts|js))$", lines[i])
            if c:
                src = re.sub(r"^(?:\.\./)*(?:tmp/[^/]+/)?", "", c.group(1))
                src = re.sub(r"^.*?/tmp[^/]*/", "", src)
                break
        code = lines[ln - 1].strip()
        where = f"units/{src}" if src else "?"
        if src and (work / src).is_file() and code:
            key = code[:50]
            for j, sl in enumerate((work / src).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if key and key in sl.strip():
                    where += f":{j}"
                    break
        out.append(f"- main.js:{ln} -> {where}\n    {code[:200]}")
        if len(out) >= 8:
            break
    return "\n".join(out)


def _evidence(v: Dict[str, Any]) -> str:
    detail = v.get("detail", "") or ""
    if v.get("platform") == "godot":
        errs = v.get("console_errors_detail") or v.get("console_errors")
        return detail[-9000:] + ("\n\nERRORS (full):\n" + json.dumps(errs, indent=1)[:9000] if errs else "")
    if v.get("gate_verdict") == "ugly-look" or v.get("_look"):
        # a look pass (service._look_pass): the game plays, the whole detail is the job
        return "LOOK PASS (the game plays; `./check` fails until the looks below are fixed AND it still plays):\n" + detail[-9000:]
    keep = [l for l in detail.splitlines()
            if any(k in l for k in ("VERDICT", "addon", "[game]", "PAGEERROR", "probe", "core loop",
                                    "CONSOLE_ERRORS_JSON", "idle:", "assets:"))]
    errs = v.get("console_errors_detail") or v.get("console_errors")
    trans = (v.get("transcript") or "")[-3000:]
    return ("\n".join(keep)[-12000:] + ("\n\nERRORS (full):\n" + json.dumps(errs, indent=1)[:12000] if errs else "")
            + ("\n\nPLAY TRANSCRIPT (what the gate's bot did and saw):\n" + trans if trans else ""))


def _past_fixes(family: str, sig: str, limit: int = 3) -> str:
    """Earlier successful repairs of similar failures, as hints."""
    if not _FIXES.is_file():
        return ""
    words = set(re.findall(r"[A-Za-z_]{4,}", sig))
    scored = []
    for line in _FIXES.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]:
        try:
            f = json.loads(line)
        except Exception:
            continue
        overlap = len(words & set(re.findall(r"[A-Za-z_]{4,}", f.get("signature", ""))))
        score = overlap + (2 if f.get("family") == family else 0)
        if overlap:
            scored.append((score, f))
    scored.sort(key=lambda x: -x[0])
    return "\n\n".join(f"- [{f.get('family')}] {f.get('signature')}\n  fixed in: {', '.join(f.get('files', []))}\n"
                        + "\n".join("    " + l for l in (f.get("diff") or "").splitlines()[:40])
                        for _, f in scored[:limit])


def _spec_block(plan: Any) -> str:
    def dump(x: Any) -> Any:
        if x is None:
            return None
        if hasattr(x, "model_dump"):
            return x.model_dump()
        if hasattr(x, "dict"):
            try:
                return x.dict()
            except Exception:
                pass
        return x
    spec = dump(getattr(plan, "spec", None)) or {}
    units = [{"id": u.id, "title": getattr(u, "title", ""), "kind": getattr(u, "kind", ""),
              "summary": (getattr(u, "summary", "") or getattr(u, "description", "") or "")[:600]}
             for u in getattr(plan, "units", []) or []]
    blob = {
        "spec": spec,
        "frontend_plan": dump(getattr(plan, "frontend_plan", None)),
        "design_spec": dump(getattr(plan, "design_spec", None)),
        "units": units,
    }
    return json.dumps(blob, indent=1, default=str)[:40000]


def _inline_sources(work: Path, where: str, budget: int = 45000) -> str:
    """The files a repair almost always needs, pasted into the brief so the
    agent skips the read-one-file-per-step warm-up (each step costs ~1 min)."""
    rels = ["integration_pass/integration_pass/glue.ts"]
    for m in re.finditer(r"units/(\S+?\.(?:ts|js))", where or ""):
        rels.append(m.group(1))
    out, seen = [], set()
    for rel in rels:
        if rel in seen or _GENERATED.search(rel) or not (work / rel).is_file():
            continue
        seen.add(rel)
        body = (work / rel).read_text(encoding="utf-8", errors="replace")
        if len(body) > budget:
            continue
        budget -= len(body)
        numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(body.splitlines(), 1))
        out.append(f"### units/{rel}\n```ts\n{numbered}\n```")
    return "\n\n".join(out)


def _brief(plan: Any, family: str, scale: str, v: Dict[str, Any], glue_contract: str,
           caps: str, platform: str, where: str = "", past: str = "", sources: str = "") -> str:
    title = getattr(getattr(plan, "spec", None), "title", "") or "the game"
    return f"""You are JULES, Prosper's repair agent. The game "{title}" was built by Prosper's pipeline but FAILED
its post-merge play gate. Your job: make THIS game fully playable and true to its spec. You are working
on a copy of the game in `units/` (your current directory is the repair folder).

## GOAL
The game must pass Prosper's real play gate — run `./check` — which merges `units/` exactly like a
build does, boots it headless, plays it (family `{family}`: its core-loop probe must pass), runs every
installed add-on's self-test, and fails on ANY game error. Done means `./check` prints
`REPAIR_CHECK_VERDICT: playable`. Beyond passing, the game must still be the game in the spec below:
same title, genre, scenes, mechanics, win and lose conditions, and size ({scale}). Never "fix" it by
deleting features, stubbing gameplay, skipping the menu, or making it trivially winnable.

## HOW TO WORK
1. Read the gate evidence below, then the code it points at. The bundle `units/main.js` is rebuilt by
   `./check`; esbuild's `// <path>.ts` comments above a crashing line name the source file.
2. Fix the ROOT CAUSE in the game's own sources: usually `units/integration_pass/integration_pass/glue.ts`
   (the wiring), sometimes a unit's own code under `units/<unit>/`.
3. Run `./check` after every meaningful change. Keep going — round after round — until it passes.
   Prosper builds are long; take the time the game needs.
4. When `./check` passes, stop and print a short summary: the cause, the files you changed, and why.

## RULES
- Edit ONLY files under `units/`. Never edit files the pipeline generates — they are restored if you
  do: `integration_pass/integration_pass/systems.ts`, `main.ts`, `scenes/*.ts`, `addons/**`, and any
  `main.js` / `index.html` / `phaser-shim.js`. Use what they export instead.
- Never touch `*.env`, never run git, never use the network, never write outside this folder.
- SPEED MATTERS: every model step costs about a minute, so use as few steps as possible. The
  key source files are pasted below: do not re-read them. When you need more, read several files in
  ONE step (issue multiple tool calls together, or one `cat a b c`). Make all related edits in one
  step, then run `./check`. Do not explore, list directories or narrate between steps.
- Write files in pieces of <=250 lines, use relative paths.
- Do not open image files.
- Platform: {platform}. Phaser 3.80 API only.
- The game is your whole job. Prosper's own code (conductor/, scripts/) is off limits and you do not
  need it: `./check` tells you everything. If you become convinced the failure is caused by Prosper
  itself (the merger, the generated files, the gate) and not by the game, write your evidence to
  `PIPELINE_SUSPECT.md` in this folder and keep fixing whatever you can in the game.

## THE GATE EVIDENCE (why it failed)
{_evidence(v)}
{('## WHERE IT CRASHED (bundle frames mapped to source files)' + chr(10) + where + chr(10)) if where else ''}
{('## PAST REPAIRS OF SIMILAR FAILURES (hints only: verify against this game before applying)' + chr(10) + past + chr(10)) if past else ''}
{('## KEY SOURCES (already read for you; line-numbered)' + chr(10) + sources + chr(10)) if sources else ''}
## THE FULL GAME SPEC (what the game must be)
{_spec_block(plan)}

## THE GLUE CONTRACT (how glue.ts may use the units)
{glue_contract or '(not available)'}

{('## ADD-ON CAPABILITIES (the installed add-ons need these from the glue)' + chr(10) + caps) if caps else ''}
"""


def _godot_sources(work: Path, text: str, budget: int = 45000) -> str:
    """The scripts and scenes the gate evidence names, pasted line-numbered into the brief."""
    out, seen = [], set()
    for m in re.finditer(r"res://([\w/.\-]+\.(?:gd|tscn))", text or ""):
        rel = m.group(1)
        if rel in seen or _GENERATED_GODOT.search(rel) or not (work / rel).is_file():
            continue
        seen.add(rel)
        body = (work / rel).read_text(encoding="utf-8", errors="replace")
        if len(body) > budget:
            continue
        budget -= len(body)
        numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(body.splitlines(), 1))
        out.append(f"### units/{rel}\n```\n{numbered}\n```")
    return "\n\n".join(out)


def _brief_godot(plan: Any, family: str, scale: str, v: Dict[str, Any], mode: str, past: str, sources: str,
                 files: str) -> str:
    title = getattr(getattr(plan, "spec", None), "title", "") or "the game"
    return f"""You are JULES, Prosper's repair agent. The game "{title}" is a Godot 4 ({mode.upper()}) project built by
Prosper's pipeline. It FAILED Prosper's gate repeatedly. Your job: make THIS game fully playable and true to
its spec. You are working on a copy of the assembled Godot project in `units/` (your current directory is the
repair folder; `units/project.godot` is the project root, so `res://x` is `units/x`).

## GOAL
`./check` runs Prosper's real gate: headless Godot parse of every script, then a web export played in a
headless browser (menu -> game, input, frames, game errors). Done means `./check` prints
`REPAIR_CHECK_VERDICT: playable`. The game must still be the game in the spec below: same title, scenes,
mechanics, win and lose conditions, size ({scale}). Never fix it by deleting features, stubbing gameplay,
skipping the menu or making it trivially winnable.

## HOW TO WORK
1. Read the gate evidence below and the sources it names (pasted). Fix the ROOT CAUSE in the game's own files.
2. Run `./check` after every meaningful change. Keep going until it passes. Take the time the game needs.
3. When it passes, stop and print a short summary: the cause, the files you changed, and why.

## GODOT 4 RULES THAT BREAK THIS PIPELINE'S GAMES
- Menu scene change REMOVES the wrapper: `game.gd` must create its own player, camera and world.
- A script that extends Node cannot be the physics body; create CharacterBody3D/2D in code if needed.
- `_ready` runs at `add_child`: set values (meta, properties) BEFORE `add_child`, or pass them via `init()`.
- Preloaded files must exist; a script used as a class needs `class_name` (and must not collide with an autoload name).
- Use `var x = expr` (untyped) when the type is not obvious. Godot 4 syntax only (`@export`, `await`, signals as objects).
- Environment goes in a `WorldEnvironment` node, not on a plain Node3D.

## RULES
- Edit ONLY files under `units/`. Never edit `units/scripts/_prosper/` (restored if you do). Never touch `*.env`, never
  run git, never use the network, never write outside this folder.
- SPEED MATTERS: every model step costs about a minute. The key sources are pasted below: do not re-read them.
  Read several files in ONE step (`cat a b c`), make all related edits in one step, then run `./check`.
- Do not open image files. Do not explore or narrate between steps.
- If you become convinced the failure is caused by Prosper itself and not the game, write your evidence to
  `PIPELINE_SUSPECT.md` in this folder and keep fixing the game.

## THE GATE EVIDENCE (why it failed)
{_evidence(v)}
{('## PAST REPAIRS OF SIMILAR FAILURES (hints only)' + chr(10) + past + chr(10)) if past else ''}
## PROJECT FILES
{files}

{('## KEY SOURCES (line-numbered)' + chr(10) + sources + chr(10)) if sources else ''}
## THE FULL GAME SPEC
{_spec_block(plan)}
"""


def _write_check(rdir: Path, platform: str, family: str, mode: str = "2d") -> None:
    sh = rdir / "check"
    sh.write_text(f"#!/bin/bash\n# Prosper's real merge + play gate on ./units (read-only for you).\n"
                  f"cd \"$(dirname \"$0\")\" && exec {PY} {CHECK} units --platform '{platform}' --family '{family}' --mode '{mode}'\n")
    sh.chmod(0o755)


_QUOTA = "free-model token quota"
# A spent daily/monthly allowance answers at once with an error line, so the agent neither hangs nor makes progress: switch key or model.
# TokenMix keys ("Daily request limit exceeded: 500 requests per day for unpaid users") stalled a whole swarm of repairs on 2026-10-05.
_QUOTA_RE = re.compile(r"free-model token quota|Daily request limit exceeded|requests per day|insufficient (?:quota|balance|credit)|quota (?:exceeded|exhausted)", re.I)


def _newest_mtime(*roots: Path) -> float:
    m = 0.0
    for r in roots:
        try:
            for f in r.rglob("*"):
                try:
                    m = max(m, f.stat().st_mtime)
                except OSError:
                    pass
        except OSError:
            pass
    return m


def _run_agent(args: List[str], rdir: Path, env: Dict[str, str], timeout: float,
               stop: Optional[threading.Event] = None) -> tuple:
    """Run opencode, killing it if the provider reports a spent quota (it hangs
    instead of exiting) or if it makes no progress for STALL minutes.
    Returns (output, reason-it-was-stopped-or-empty)."""
    stall_s = 60 * int(os.environ.get("PROSPER_REPAIR_STALL_MINUTES", "4"))
    outp = rdir / ".agent_out.txt"
    with outp.open("wb") as fh:
        proc = subprocess.Popen(args, cwd=str(rdir), env=env, stdin=subprocess.DEVNULL,
                                stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
    t0 = last = time.time()
    seen, why = -1, ""
    while proc.poll() is None:
        time.sleep(3)
        now = time.time()
        txt = outp.read_text(encoding="utf-8", errors="replace") if outp.exists() else ""
        logs = _newest_mtime(rdir / ".oc" / "data", rdir / "src", rdir / "units")
        sig = len(txt)
        if sig != seen or logs > last:
            seen, last = sig, max(now, logs) if logs > last else now
        if stop is not None and stop.is_set():
            why = "cancelled"
        elif _QUOTA_RE.search(txt):
            why = "provider quota reached"
        elif now - last > stall_s:
            why = f"no progress for {stall_s // 60} min"
        elif now - t0 > timeout:
            why = "round timed out"
        if why:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass
            proc.wait()
            break
    out = outp.read_text(encoding="utf-8", errors="replace") if outp.exists() else ""
    return out, why


def _resume_from_previous(root: Path, work: Path) -> None:
    """A restart used to throw away hours of repair work (only a passing repair
    is copied back). Start from the newest earlier repair's edited files instead;
    ``base`` stays the pristine build so the diff/journal still show the full fix."""
    try:
        last = None
        for line in (root / "repairs.jsonl").read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            if d.get("files_changed") and d.get("repair"):
                last = d
        if not last:
            return
        prev = root / "repair" / last["repair"] / "units"
        for rel in last["files_changed"]:
            src = prev / rel
            if src.is_file() and not _GENERATED.search(rel):
                (work / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, work / rel)
    except Exception:
        pass


# Racers start from different angles so they do not all chase the same wrong cause.
_HINTS = ("",
          "YOUR ANGLE: run ./check first, trace the live failure backwards from the crashing line, and "
          "if glue.ts is structured wrongly rewrite that part of it cleanly rather than patching around it.",
          "YOUR ANGLE: compare glue.ts against the glue contract and the add-on capabilities line by line "
          "and fix every mismatch you find in one pass before running ./check again.")
_ALLOC = threading.Lock()
import itertools
_KEY_TURN = itertools.count()
_WIN = threading.Lock()


def run_repair(svc: Any, plan: Any, units_dir: Path, platform: str, family: str,
               play_v: Dict[str, Any], log: Callable[[str], None] = print,
               mode: str = "2d") -> Optional[Dict[str, Any]]:
    """Repair a failed build. Up to PROSPER_REPAIR_RACERS (default 2) sessions race, each in its own
    copy of the game on its own key; the first to pass the real gate wins and the rest are cancelled.
    A hung provider request then costs nothing while another session is still working."""
    if not enabled():
        return None
    racers = max(1, min(int(os.environ.get("PROSPER_REPAIR_RACERS", "2")), len(_keys()) or 1, len(_HINTS)))
    stop, won, results = threading.Event(), threading.Event(), queue.Queue()
    if racers == 1:
        return _repair_one(svc, plan, units_dir, platform, family, play_v, log, 0, stop, won, mode)

    def _go(i: int) -> None:
        try:
            results.put(_repair_one(svc, plan, units_dir, platform, family, play_v, log, i, stop, won, mode))
        except Exception as e:
            log(f"[jules] racer {i + 1} crashed: {e}")
            results.put(None)

    log(f"[jules] racing {racers} repair sessions")
    for i in range(racers):
        threading.Thread(target=_go, args=(i,), daemon=True).start()
    for _ in range(racers):
        r = results.get()
        if r is not None:
            stop.set()
            return r
    return None


def _repair_one(svc: Any, plan: Any, units_dir: Path, platform: str, family: str,
                play_v: Dict[str, Any], log: Callable[[str], None], racer: int,
                stop: threading.Event, won: threading.Event, mode: str = "2d") -> Optional[Dict[str, Any]]:
    """One repair session in its own working copy. Returns the passing play verdict
    (after copying the repaired sources back into ``units_dir``), or None."""
    pid = plan.spec.id
    root = Path(units_dir).parent
    with _ALLOC:
        n = 1
        while (root / "repair" / f"r{n}").exists():
            n += 1
        rdir = root / "repair" / f"r{n}"
        rdir.mkdir(parents=True)
    work = rdir / "units"
    shutil.copytree(units_dir, work, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    base = _snapshot(work)
    godot = "godot" in (platform or "").lower()
    gen_re = _GENERATED_GODOT if godot else _GENERATED
    if racer == 0 and not godot:
        _resume_from_previous(root, work)
    generated = {k: v for k, v in base.items() if gen_re.search(k)}

    try:
        if godot:
            from conductor.build_skills import plan_scale
            glue_contract, caps, scale = "", "", plan_scale(plan)
            raise StopIteration
        from conductor import addons as _addons
        from conductor import phaser_integration as _phi
        from conductor.build_skills import plan_scale
        cat = _phi.catalog(work)
        glue_contract = _phi.glue_prompt(cat, [], _phi.helpers(work, cat))
        fam, chosen = _addons.for_plan(plan)
        caps = _addons.glue_block(fam, chosen)
        scale = plan_scale(plan)
    except StopIteration:
        pass
    except Exception as e:
        glue_contract, caps, scale = "", "", "small"
        log(f"[jules] context partly unavailable: {e}")

    ev_text = json.dumps(play_v.get("console_errors_detail") or play_v.get("console_errors") or "") + (play_v.get("detail") or "")
    if godot:
        files = "\n".join(f"- {k}" for k in sorted(base) if k.endswith((".gd", ".tscn", ".godot")) and not gen_re.search(k))
        brief = _brief_godot(plan, family, scale, play_v, mode, _past_fixes(family, _signature(play_v)),
                             _godot_sources(work, ev_text + str(play_v.get("detail") or "")), files)
    else:
        where = _map_stack(work, ev_text)
        brief = _brief(plan, family, scale, play_v, glue_contract, caps, platform, where=where,
                       past=_past_fixes(family, _signature(play_v)), sources=_inline_sources(work, where))
    if not godot:
        try:
            from conductor.judging import scout as _scout
            _sb = _scout.block(_scout.scout(Path(units_dir), getattr(getattr(plan, "spec", None), "description", "") or "", family))
            if _sb:
                brief += "\n" + _sb
        except Exception as _e:
            log(f"[jules] scout skipped: {_e}")
    if _HINTS[racer % len(_HINTS)]:
        brief += "\n## " + _HINTS[racer % len(_HINTS)] + "\n"
    (rdir / "REPAIR_BRIEF.md").write_text(brief, encoding="utf-8")
    _write_check(rdir, platform, family, mode)
    if play_v.get("_look"):
        # read by scripts/repair_check.py: a look pass is only passed by a copy that plays AND looks better than this
        (rdir / "LOOK_PASS").write_text(json.dumps(play_v["_look"]), encoding="utf-8")

    keys = _keys()
    model = _model(keys)
    oc = rdir / ".oc"
    oc.mkdir(exist_ok=True)
    (oc / "opencode.json").write_text(json.dumps(_opencode_config(model), indent=1))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("VYCE", "XKIRO"))}
    env.update({"OPENCODE_CONFIG": str(oc / "opencode.json"), "XDG_DATA_HOME": str(oc / "data"),
                "PWD": str(rdir)})
    # Sessions start from successive keys, not always key 0: ten builds repairing at once all landed on the first two keys.
    ki = (next(_KEY_TURN) + racer) % len(keys) if keys else 0
    if keys:
        env["PROSPER_REPAIR_KEY"] = os.environ[keys[ki]]

    # a caller may cap this repair (a last-chance rescue of a build that is about to fail): play_v["_budget_rounds"/"_budget_minutes"]
    max_rounds = int(play_v.get("_budget_rounds") or os.environ.get("PROSPER_REPAIR_MAX_ROUNDS", "20"))
    deadline = time.time() + 60 * int(play_v.get("_budget_minutes") or os.environ.get("PROSPER_REPAIR_MAX_MINUTES", "360"))
    round_s = 60 * int(os.environ.get("PROSPER_REPAIR_ROUND_MINUTES", "90"))
    journal = root / "repairs.jsonl"
    before_sig = _signature(play_v)
    v = play_v
    fallbacks = _fallbacks(model)
    # "" = nothing changed yet, so a first stalled round already counts.
    stuck, prev_changed, last_sus = 0, "", ""
    log(f"[jules] {pid}: repair r{n} started with {model} ({len(keys)} key(s)); failure: {before_sig}")
    _emit(svc, pid, "repair.begin", {"repair": f"r{n}", "model": model, "failure": before_sig,
                                     "max_rounds": max_rounds})

    round_times: List[float] = []
    for rnd in range(1, max_rounds + 1):
        if stop.is_set():
            return None
        if time.time() > deadline:
            log(f"[jules] {pid}: time budget spent after {rnd - 1} round(s)")
            break
        # Do not begin a round the remaining budget cannot finish: a cut-off round leaves a half-written game.
        from conductor import headroom as _hr
        _late = _hr.too_late(deadline - time.time(), round_times)
        if _late:
            log(f"[jules] {pid}: {_late}")
            break
        if rnd == 1:
            msg = "Read REPAIR_BRIEF.md in this folder and do the job it describes."
            args = ["opencode", "run", "-m", model, msg]
        else:
            msg = ("Prosper re-ran its real play gate on your copy and it is still NOT playable. "
                   "Latest evidence:\n" + _evidence(v)[-6000:] +
                   "\nKeep working from where you are (REPAIR_BRIEF.md has the full context) until ./check passes.")
            args = ["opencode", "run", "-m", model, "--continue", msg]
        t0 = time.time()
        agent_out, why = _run_agent(args, rdir, env, max(60, min(round_s, deadline - time.time())), stop)
        # A hung provider request is the usual cause of a stall: retry the same
        # session right away instead of paying a whole gate round for it.
        hangs = 0
        while ("no progress" in why and hangs < int(os.environ.get("PROSPER_REPAIR_HANG_RETRIES", "8"))
               and time.time() - t0 < round_s and time.time() < deadline):
            hangs += 1
            log(f"[jules] {pid}: model request hung ({why}); retrying session ({hangs})")
            # Two hung requests in a row mean this model is not answering: move to the next one now instead of waiting out eight.
            if hangs >= 2 and fallbacks:
                model = fallbacks.pop(0)
                (oc / "opencode.json").write_text(json.dumps(_opencode_config(model), indent=1))
                log(f"[jules] {pid}: {hangs} hung requests; switching model to {model}")
            more, why = _run_agent(
                ["opencode", "run", "-m", model, "--continue",
                 "Your last request timed out. Continue exactly where you left off."],
                rdir, env, max(60, min(round_s - (time.time() - t0), deadline - time.time())), stop)
            agent_out += "\n" + more
        if stop.is_set():
            return None
        if why:
            log(f"[jules] {pid}: round {rnd} agent stopped ({why})")
        (rdir / f"round{rnd}.log").write_text(agent_out[-200000:], encoding="utf-8", errors="replace")
        if (_QUOTA_RE.search(agent_out) or "no progress" in why) and len(keys) > 1:
            ki = (ki + 1) % len(keys)
            env["PROSPER_REPAIR_KEY"] = os.environ[keys[ki]]
            log(f"[jules] {pid}: {why or 'provider quota'}; switching to key {ki + 1}/{len(keys)}")

        # Restore anything generated the agent touched, then judge it ourselves.
        now = _snapshot(work)
        restored = [k for k, body in generated.items() if now.get(k) != body]
        for k in restored:
            (work / k).write_text(generated[k], encoding="utf-8")
        try:
            v = _check(work, platform, family, pid, mode)
        except Exception as e:
            v = {"verdict": "error", "detail": f"repair check crashed: {e}"}
        if v.get("verdict") == "playable":
            # The agent's glue must meet the same contract as the pipeline's
            # (d072e129's repair drew its own HUD text beside the HUD overlay).
            gd = _glue_contract_defect(work)
            if gd:
                v = {**v, "verdict": "glue-contract", "detail": gd,
                     "console_errors_detail": [gd]}
        changed, diff = _diff(base, _snapshot(work))
        if v.get("verdict") == "playable":
            # A green gate is not enough: reject a repair that stubbed out the feature or faked what the gate reads.
            try:
                from conductor import repair_review as _rr
                _rv = _rr.review(diff)
            except Exception:
                _rv = {"gaming": False}
            if _rv.get("gaming"):
                _why = "; ".join(_rv["reasons"])
                log(f"[jules] {pid}: round {rnd} turned the gate green but looks like gaming ({_why}); rejected")
                v = {**v, "verdict": "repair-gaming",
                     "detail": f"Your last change passed the gate by cheating: {_why}. Fix the real cause instead.",
                     "console_errors_detail": [_why]}
        # A model that keeps stalling without touching the game gets replaced
        # (the session continues on the fallback with the same context).
        stuck = stuck + 1 if (why and diff == prev_changed) else 0
        prev_changed = diff
        if stuck >= 2 and fallbacks:
            model = fallbacks.pop(0)
            (oc / "opencode.json").write_text(json.dumps(_opencode_config(model), indent=1))
            stuck = 0
            log(f"[jules] {pid}: no progress on two rounds; switching model to {model}")
        round_times.append(time.time() - t0)
        entry = {"round": rnd, "repair": f"r{n}", "model": model, "minutes": round((time.time() - t0) / 60, 1),
                 "failure_before": before_sig, "verdict_after": v.get("verdict"),
                 "failure_after": _signature(v) if v.get("verdict") != "playable" else "",
                 "files_changed": changed, "restored_generated": restored, "ts": time.time()}
        with journal.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({**entry, "diff": diff[:60000]}) + "\n")
        _emit(svc, pid, "repair.round", {
            "round": rnd, "max_rounds": max_rounds, "model": model, "verdict": v.get("verdict"),
            "failure": entry["failure_after"] or before_sig, "files_changed": changed,
            "minutes": entry["minutes"], "stopped": why or ""})
        sus = pipeline_suspicions(rdir)
        if sus and sus != last_sus:
            last_sus = sus
            with journal.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"round": rnd, "repair": f"r{n}", "pipeline_suspect": sus}) + "\n")
            log(f"[jules] {pid}: ⚠️ agent suspects the pipeline: {sus[:200]}")
        log(f"[jules] {pid}: round {rnd} -> {v.get('verdict')} ({len(changed)} file(s) changed"
            + (f", restored {len(restored)} generated" if restored else "") + ")")
        if v.get("verdict") == "playable":
            with _WIN:
                if won.is_set() or stop.is_set():
                    return None
                won.set()
                stop.set()
            for rel in changed:
                src, dst = work / rel, Path(units_dir) / rel
                if src.is_file():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                elif dst.is_file():
                    dst.unlink()
            log(f"[jules] {pid}: ✅ repaired in {rnd} round(s); copied {len(changed)} file(s) back")
            try:
                _FIXES.parent.mkdir(parents=True, exist_ok=True)
                with _FIXES.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"ts": time.time(), "project": pid, "family": family,
                                         "signature": before_sig, "files": changed, "model": model,
                                         "rounds": rnd, "diff": diff[:6000]}) + "\n")
            except Exception:
                pass
            return {**v, "repaired": True, "repair_rounds": rnd, "repair_files": changed,
                    "repair_failure": before_sig}
    log(f"[jules] {pid}: ❌ not repaired; build fails as before")
    return None


def _emit(svc: Any, pid: str, kind: str, payload: Dict[str, Any]) -> None:
    """Live progress for the UI (Jules panel); never lets a store error stop a repair."""
    try:
        from conductor.models import BuildEvent
        svc.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind=kind, payload=payload))
    except Exception:
        pass


def pipeline_suspicions(rdir: Path) -> str:
    """What Jules thinks is Prosper's fault, if it wrote anything."""
    f = rdir / "PIPELINE_SUSPECT.md"
    return f.read_text(encoding="utf-8", errors="replace")[:4000] if f.is_file() else ""


def _glue_contract_defect(work: Path) -> str:
    glue = work / "integration_pass" / "integration_pass" / "glue.ts"
    if not glue.is_file():
        return ""
    try:
        from conductor import phaser_integration as _phi
        return _phi.glue_defect(glue.read_text(encoding="utf-8", errors="replace"), _phi.catalog(work)) or ""
    except Exception:
        return ""


def _check(work: Path, platform: str, family: str, pid: str, mode: str = "2d") -> Dict[str, Any]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("prosper_repair_check", CHECK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod.check(work, platform, family, pid, mode)
