"""Turn every Prosper build into fine-tuning data (Prosper-2B).

    python scripts/export_training_set.py --workspace /workspace --out /workspace/training

Reads what the pipeline already keeps: the conductor DB (projects, units, events), each project's
`units/` tree, `repairs.jsonl` (Jules rounds with diffs), `regen-evidence.json` (gate history) and
`data/jules_fixes.jsonl`. Writes, under --out:

    prosper-2b.jsonl         one chat-format record per line, `messages` + `meta` (the SFT file)
    prosper-2b.train.jsonl   95% of projects  (split by project, so no build leaks across files)
    prosper-2b.val.jsonl     5% of projects
    prosper-2b.json          the same records as one JSON array (only with --json)
    manifest.json            counts per record type, per outcome, token estimate, redactions

Sources (`meta.source`): `pipeline_build` (what real builds produced; third-party model output), `seed_pack` (the hand-built template
packs in data/skills/templates) and `git_history` (this repo's fix commits). Use --sources to pick.

Record types (`meta.type`):
    unit_build      project spec + unit spec  ->  the files the unit shipped (approved units only)
    gate_failure    gate verdict + error text + unit blame  ->  what the failure was (diagnosis)
    repair          failure before  ->  the diff that fixed it (or failed to), outcome per Jules round
    seed_part       template description + one part  ->  that part's files   (seed_pack)
    git_fix         description of a pipeline problem  ->  the code diff that fixed it   (git_history)
    build_outcome   spec  ->  final result, the gates it failed on the way, regens, repairs, whether it is real

Quality labels, so training can filter: `meta.quality` is `good` (passed the play gate with a real
bundle), `suspect` (passed but the bundle looks like a unit demo or the unit imports are missing) or
`failed`. Failures and failed repairs are kept on purpose (with `meta.outcome`) as negative examples.

Secrets: every value in the backend `.env`, plus token-shaped strings, is replaced with <REDACTED> in
every record; the count is in the manifest. Provider terms: outputs of third-party models are inside
this data; check each provider's terms before training on it (see Docs/PROSPER-2B-DATASET.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional

SYSTEM_BUILD = ("You are Prosper's unit builder. Given a game spec and one unit of its decomposition, "
                "write the unit's source files. Output each file as a block with its path.")
SYSTEM_DIAG = ("You are Prosper's build doctor. Given a failed gate (verdict, error text, build context), "
               "say which unit is to blame, the root cause and the fix.")
SYSTEM_REPAIR = ("You are Jules, Prosper's repair agent. Given a failed play gate, return the minimal diff "
                 "that makes the game pass its gate without changing its spec.")
SYSTEM_OUTCOME = "You are Prosper's build reviewer. Summarise how a build went and whether the game is real."

TEXT_EXT = {".ts", ".tsx", ".js", ".mjs", ".cjs", ".json", ".html", ".css", ".md", ".gd", ".tscn", ".py", ".yaml", ".yml"}
SKIP_DIRS = {"node_modules", "prosper", "asset_manifest", "web3d_play", "debug", "_stale_units", "repair", "__pycache__", ".oc"}
SKIP_FILES = {"main.js", "phaser-shim.js", "scenes.json", "ATTRIBUTIONS.md"}   # merged bundle and pipeline-owned files
MAX_FILE = 60_000
MAX_UNIT = 200_000

_TOKEN_RES = [re.compile(p) for p in (
    r"nvapi-[A-Za-z0-9_\-]{20,}", r"sk-[A-Za-z0-9_\-]{20,}", r"mstrl_[A-Za-z0-9_\-]{20,}", r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"AKIA[0-9A-Z]{16}", r"AIza[0-9A-Za-z_\-]{30,}", r"xox[baprs]-[A-Za-z0-9\-]{10,}", r"(?i)bearer\s+[A-Za-z0-9_\-\.]{24,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
)]


_PII_RES = [(re.compile(p), r) for p, r in (
    (r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", "<EMAIL>"),
    (r"/(?:home|Users)/[^/\s\"'`:]+", "/home/<USER>"),
    (r"[A-Za-z]:\\Users\\[^\\\s\"'`:]+", "C:\\Users\\<USER>"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<IP>"),
)]


class Scrubber:
    """Replaces secrets with <REDACTED>; with pii=True also emails, home folders and IP addresses (used for builds that leave the machine)."""
    def __init__(self, secrets: Iterable[str], pii: bool = False):
        self.secrets = sorted({s for s in secrets if len(s) >= 12}, key=len, reverse=True)
        self.count = 0
        self.pii = pii

    def __call__(self, text: str) -> str:
        if not text:
            return text
        for s in self.secrets:
            if s in text:
                self.count += text.count(s)
                text = text.replace(s, "<REDACTED>")
        for rx in _TOKEN_RES:
            text, n = rx.subn("<REDACTED>", text)
            self.count += n
        if self.pii:
            for rx, repl in _PII_RES:
                text, n = rx.subn(lambda _m, r=repl: r, text)
                self.count += n
        return text


def env_secrets(backend: Path) -> List[str]:
    vals: List[str] = []
    for f in (backend / ".env", backend / ".env3", Path("/tmp/prosper_secret")):
        try:
            for line in f.read_text(errors="ignore").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
                    vals.extend(x.strip() for x in v.split(",") if x.strip())
                elif f.name == "prosper_secret":
                    vals.append(line.strip())
        except OSError:
            pass
    return vals


def read_text(p: Path) -> Optional[str]:
    try:
        if p.stat().st_size > MAX_FILE:
            return None
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def unit_files(unit_dir: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    total = 0
    for p in sorted(unit_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT or p.name in SKIP_FILES:
            continue
        rel = p.relative_to(unit_dir)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        t = read_text(p)
        if t is None or not t.strip():
            continue
        total += len(t)
        if total > MAX_UNIT:
            break
        out[str(rel)] = t
    return out


def render_files(files: Dict[str, str]) -> str:
    return "\n\n".join(f"=== {path} ===\n{code}" for path, code in files.items())


def j(s: Optional[str]) -> dict:
    try:
        v = json.loads(s or "")
        return v if isinstance(v, dict) else {}
    except Exception:
        return {}


def first_error(detail: str) -> str:
    """The line a person would read first: skip stack-frame lines and unwrap a JSON-list detail."""
    d = (detail or "").strip()
    if d.startswith("["):
        try:
            v = json.loads(d)
            d = str(v[0]) if v else d
        except Exception:
            pass
    lines = [ln.strip() for ln in d.replace("\\n", "\n").splitlines() if ln.strip()]
    for ln in lines:
        if not re.match(r"^(at |\.\.\.|\}|\])", ln) and "http://" not in ln[:60]:
            return ln[:300]
    return (lines[0] if lines else "")[:300]


def short(s: str, n: int) -> str:
    s = s or ""
    return s if len(s) <= n else s[:n] + " …[truncated]"


def rec(system: str, user: str, assistant: str, **meta) -> dict:
    meta.setdefault("source", "pipeline_build")
    return {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user},
                         {"role": "assistant", "content": assistant}], "meta": meta}


# ── per-project facts ───────────────────────────────────────────────────────────────────────────
class Project:
    def __init__(self, row: dict, units: List[dict], events: List[dict], root: Path):
        self.id = row["id"]
        self.spec = j(row["spec_json"])
        self.title = row["title"]
        self.genre = row["genre"] or self.spec.get("genre", "")
        self.platform = row["platform"] or self.spec.get("platform", "")
        self.units = units
        self.events = events
        self.root = root                       # <workspace>/projects/<id>
        self.repairs = self._jsonl(root / "repairs.jsonl")
        self.regen = self._json(root / "regen-evidence.json")

    @staticmethod
    def _jsonl(p: Path) -> List[dict]:
        out = []
        try:
            for line in p.read_text(errors="ignore").splitlines():
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
        except OSError:
            pass
        return out

    @staticmethod
    def _json(p: Path) -> dict:
        try:
            return json.loads(p.read_text(errors="ignore"))
        except Exception:
            return {}

    def play_events(self) -> List[dict]:
        out = []
        for e in self.events:
            if e["kind"] == "browser.play":
                d = j(e["payload"])
                out.append({"verdict": d.get("verdict") or d.get("gate_verdict"), "detail": d.get("detail", ""), "ts": e["created_at"]})
        return out

    def failed_events(self) -> List[dict]:
        return [dict(j(e["payload"]), ts=e["created_at"]) for e in self.events if e["kind"] == "build.failed"]

    def final_verdict(self) -> str:
        plays = self.play_events()
        return (plays[-1]["verdict"] if plays else "") or ""

    def real_game(self) -> bool:
        """The final bundle holds the game, not one unit's demo: main.js is big and imports the genre units."""
        main = self.root / "units" / "main.js"
        try:
            size = main.stat().st_size
            text = main.read_text(errors="ignore")
        except OSError:
            return False
        names = {u["unit_id"] for u in self.units if u["unit_id"] not in {"contracts", "integration_pass", "design_subagent"}}
        seen = sum(1 for n in names if f"/{n}/" in text)
        return size > 15_000 and seen >= max(2, len(names) // 2)

    def quality(self) -> str:
        v = self.final_verdict()
        if not v:
            return "incomplete"                # never reached the play gate: neither a success nor a gate failure
        if v == "playable":
            return "good" if self.real_game() else "suspect"
        return "failed"


# ── record builders ──────────────────────────────────────────────────────────────────────────────
def spec_text(p: Project) -> str:
    s = p.spec
    return (f"Game: {p.title}\nGenre: {p.genre}\nPlatform: {p.platform}\nOne line: {s.get('one_liner', '')}\n"
            f"Description: {short(s.get('description', ''), 1500)}\nConstraints: {short(json.dumps(s.get('constraints', '')), 600)}")


def unit_build_records(p: Project) -> Iterator[dict]:
    for u in p.units:
        if u["state"] != "approved" or u["unit_id"] in {"contracts", "design_subagent"}:
            continue
        d = p.root / "units" / u["unit_id"]
        if not d.is_dir():
            continue
        files = unit_files(d)
        if not files:
            continue
        body = j(u["body_json"])
        user = (f"{spec_text(p)}\n\nUnit: {body.get('id', u['unit_id'])} ({body.get('kind', '')})\n"
                f"Summary: {body.get('summary', '')}\nDeliverables: {body.get('deliverables', '')}\n"
                f"Depends on: {body.get('depends_on', '')}\nNotes: {body.get('notes', '')}")
        yield rec(SYSTEM_BUILD, user, render_files(files), type="unit_build", project=p.id, unit=u["unit_id"],
                  genre=p.genre, platform=p.platform, patch_rounds=u["patch_rounds"], vision_score=u["vision_score"],
                  outcome="approved", quality=p.quality(), files=len(files))


def gate_failure_records(p: Project) -> Iterator[dict]:
    seen = set()
    for ev in p.play_events():
        if ev["verdict"] in (None, "", "playable") or not ev["detail"]:
            continue
        h = hashlib.sha1(ev["detail"][:400].encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        user = f"{spec_text(p)}\n\nPlay gate verdict: {ev['verdict']}\nEvidence:\n{short(ev['detail'], 3000)}"
        fixed_by = next((r for r in p.repairs if (r.get("failure_before") or "")[:80] == ev["detail"][:80]), None)
        assistant = (f"Verdict: {ev['verdict']}.\nFirst error line: {first_error(ev['detail'])}\n"
                     + (f"Fixed by Jules ({fixed_by.get('model')}): files {', '.join(fixed_by.get('files_changed', []))}; "
                        f"result {fixed_by.get('verdict_after')}." if fixed_by else
                        "No repair recorded for this exact failure; the regen loop rebuilt the unit instead."))
        yield rec(SYSTEM_DIAG, user, assistant, type="gate_failure", project=p.id, genre=p.genre, platform=p.platform,
                  verdict=ev["verdict"], outcome="repaired" if fixed_by else "regen", quality="failed")
    for f in p.failed_events():
        det = f.get("detail", "")
        h = hashlib.sha1(det[:400].encode()).hexdigest()
        if not det or h in seen:
            continue
        seen.add(h)
        yield rec(SYSTEM_DIAG, f"{spec_text(p)}\n\nBuild failed at stage {f.get('stage')} ({f.get('verdict')}):\n{short(det, 3000)}",
                  f"Stage {f.get('stage')} failed with {f.get('verdict')}. {first_error(det)}",
                  type="gate_failure", project=p.id, genre=p.genre, platform=p.platform, verdict=f.get("verdict"),
                  outcome="build_failed", quality="failed")


def repair_records(p: Project) -> Iterator[dict]:
    for r in p.repairs:
        diff = r.get("diff") or ""
        if not r.get("failure_before"):
            continue
        ok = r.get("verdict_after") == "playable"
        user = (f"{spec_text(p)}\n\nFailure before repair:\n{short(r['failure_before'], 3000)}\n"
                f"Files in play: {', '.join(r.get('files_changed', []))}")
        assistant = short(diff, 24_000) if diff else "(no files changed)"
        yield rec(SYSTEM_REPAIR, user, assistant, type="repair", project=p.id, genre=p.genre, platform=p.platform,
                  model=r.get("model"), minutes=r.get("minutes"), round=r.get("round"),
                  verdict_after=r.get("verdict_after"), failure_after=short(r.get("failure_after") or "", 300),
                  outcome="fixed" if ok else "not_fixed", quality="good" if ok and p.quality() == "good" else ("suspect" if ok else "failed"))


def outcome_record(p: Project) -> dict:
    plays = p.play_events()
    reasons = Counter((e["verdict"] or "?") + ": " + first_error(e["detail"])[:140]
                      for e in plays if e["verdict"] not in (None, "", "playable"))
    regens = sum(1 for e in p.events if e["kind"] in ("regen.start", "build.regen"))
    approved = sum(1 for u in p.units if u["state"] == "approved")
    q = p.quality()
    assistant = (f"Result: {p.final_verdict() or 'no play verdict yet'} ({q}). Units approved: {approved}/{len(p.units)}. "
                 f"Jules rounds: {len(p.repairs)} (fixed {sum(1 for r in p.repairs if r.get('verdict_after') == 'playable')}). "
                 f"Real game in bundle: {p.real_game()}.\nGate failures on the way:\n"
                 + ("\n".join(f"- {k} (x{v})" for k, v in reasons.most_common(12)) or "- none"))
    return rec(SYSTEM_OUTCOME, spec_text(p), assistant, type="build_outcome", project=p.id, genre=p.genre, platform=p.platform,
               final_verdict=p.final_verdict(), quality=q, units=len(p.units), approved=approved, jules_rounds=len(p.repairs),
               regens=regens)


def jules_fix_records(path: Path) -> Iterator[dict]:
    """data/jules_fixes.jsonl, the repair agent's own log, kept whatever its shape: any line with a failure and a fix."""
    try:
        lines = path.read_text(errors="ignore").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        fail = d.get("failure") or d.get("failure_before") or d.get("error")
        fix = d.get("diff") or d.get("fix") or d.get("summary")
        if fail and fix:
            yield rec(SYSTEM_REPAIR, short(str(fail), 3000), short(str(fix), 12_000), type="repair", source="jules_fixes.jsonl",
                      outcome=str(d.get("outcome") or d.get("verdict_after") or "unknown"), quality="suspect")



SYSTEM_SEED = ("You are Prosper's template author. Given a game template's description and one of its parts, write that "
               "part's source files. Output each file as a block with its path.")
SYSTEM_CHANGE = ("You are a Prosper maintainer. Given a description of a pipeline problem or change, write the code diff.")


def seed_pack_records(backend: Path) -> Iterator[dict]:
    """Hand-built template packs shipped in the repo (data/skills/templates): pack summary + part -> that part's files."""
    root = backend / "data" / "skills" / "templates"
    if not root.is_dir():
        return
    for pack in sorted(root.iterdir()):
        pj = pack / "pack.json"
        if not pj.is_file():
            continue
        try:
            meta = json.loads(pj.read_text(encoding="utf-8"))
        except Exception:
            continue
        head = (f"Template: {meta.get('name', pack.name)}\nEngine: {meta.get('engine', '')}\nFamily: {meta.get('family', '')}\n"
                f"Scale: {meta.get('scale', '')}\nSummary: {short(meta.get('summary', ''), 1200)}")
        for part in sorted(pack.iterdir()):
            if not part.is_dir() or part.name in SKIP_DIRS or part.name in {"addons", "runtime"}:
                continue
            files = unit_files(part)
            if not files:
                continue
            yield rec(SYSTEM_SEED, f"{head}\n\nPart: {part.name}", render_files(files), type="seed_part", source="seed_pack",
                      pack=meta.get("id", pack.name), engine=meta.get("engine"), platform=meta.get("engine"), family=meta.get("family"),
                      part=part.name, outcome="shipped", quality="good", files=len(files))


def git_fix_records(repo: Path, limit: int = 400) -> Iterator[dict]:
    """Commits that fixed something: message -> the code diff (python, ts, js only, small enough to learn from)."""
    import subprocess
    try:
        log = subprocess.run(["git", "-C", str(repo), "log", f"-{limit * 3}", "--format=%H%x1f%s%x1f%b%x1e"], capture_output=True,
                             text=True, timeout=60).stdout
    except Exception:
        return
    n = 0
    for entry in log.split("\x1e"):
        parts = entry.strip().split("\x1f")
        if len(parts) < 2 or not re.search(r"(?i)\b(fix|bug|crash|fail|broken|repair)", parts[1]):
            continue
        sha, subject, body = parts[0], parts[1], (parts[2] if len(parts) > 2 else "")
        try:
            diff = subprocess.run(["git", "-C", str(repo), "show", "--format=", "-U3", sha, "--", "*.py", "*.ts", "*.js", "*.cjs"],
                                  capture_output=True, text=True, timeout=60).stdout
        except Exception:
            continue
        if not diff.strip() or len(diff) > 24_000:
            continue
        body = re.sub(r"(?m)^(Co-Authored-By|Claude-Session):.*$", "", body).strip()
        yield rec(SYSTEM_CHANGE, f"{subject}\n\n{short(body, 2500)}".strip(), diff, type="git_fix", source="git_history", commit=sha[:10],
                  outcome="merged", quality="good", platform="prosper")
        n += 1
        if n >= limit:
            return

# ── a user's own builds (what the settings page downloads or donates) ──────────────────────────────────────────────────────────────
def user_secrets() -> List[str]:
    """Everything on this machine that must never leave it: provider keys from the environment and the custom-provider store."""
    vals: List[str] = []
    for k, v in os.environ.items():
        if any(w in k.upper() for w in ("KEY", "TOKEN", "SECRET", "PASSWORD", "PIN")) and len(v) >= 8:
            vals.extend(x.strip() for x in v.split(",") if len(x.strip()) >= 8)
    try:
        from core import custom_providers
        for pr in custom_providers._read().values():
            if pr.get("api_key"):
                vals.append(str(pr["api_key"]))
    except Exception:
        pass
    return vals


def user_records(workspace: Path, only_quality: Optional[List[str]] = None, include_units: bool = True) -> tuple:
    """The records from this install's own pipeline builds only (never the repo's seed packs or fix commits), scrubbed of secrets,
    emails, home folders and IPs, de-duplicated. Returns (records, manifest). Raises FileNotFoundError when there are no builds yet."""
    if not (workspace / "conductor" / "state.db").is_file():
        raise FileNotFoundError("no builds yet")
    scrub = Scrubber(user_secrets(), pii=True)
    records: List[dict] = []
    for p in load_projects(workspace):
        if include_units:
            records.extend(unit_build_records(p))
        records.extend(gate_failure_records(p))
        records.extend(repair_records(p))
        records.append(outcome_record(p))
    seen, kept = set(), []
    for r in records:
        if only_quality and r["meta"].get("quality") not in only_quality:
            continue
        for m in r["messages"]:
            m["content"] = scrub(m["content"])
        for k in ("title", "spec", "path"):                      # free text that can carry a name: scrub it too
            if isinstance(r["meta"].get(k), str):
                r["meta"][k] = scrub(r["meta"][k])
        h = hashlib.sha1(json.dumps(r["messages"], sort_keys=True).encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        r["meta"]["id"] = h[:16]
        kept.append(r)
    chars = sum(len(m["content"]) for r in kept for m in r["messages"])
    manifest = {"records": len(kept), "by_type": dict(Counter(r["meta"]["type"] for r in kept)),
                "by_quality": dict(Counter(r["meta"].get("quality", "?") for r in kept)), "approx_tokens": chars // 4, "redactions": scrub.count}
    return kept, manifest


# ── driver ───────────────────────────────────────────────────────────────────────────────────────
def load_projects(ws: Path) -> List[Project]:
    db = ws / "conductor" / "state.db"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    out = []
    for row in c.execute("select * from projects order by created_at"):
        pid = row["id"]
        units = [dict(r) for r in c.execute("select * from units where project_id=?", (pid,))]
        events = [dict(r) for r in c.execute("select * from events where project_id=? order by id", (pid,))]
        out.append(Project(dict(row), units, events, ws / "projects" / pid))
    c.close()
    return out


def split_of(project_id: str, val_pct: int = 5) -> str:
    return "val" if int(hashlib.sha1(project_id.encode()).hexdigest(), 16) % 100 < val_pct else "train"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", default=os.getenv("PROSPER_WORKSPACE", "/workspace"))
    ap.add_argument("--backend", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--out", default=None, help="default <workspace>/training")
    ap.add_argument("--json", action="store_true", help="also write one JSON array (can be very large)")
    ap.add_argument("--only-quality", choices=["good", "suspect", "failed"], nargs="+", help="keep only these quality labels")
    ap.add_argument("--no-units", action="store_true", help="skip unit_build records (the biggest ones)")
    ap.add_argument("--sources", nargs="+", default=["pipeline_build", "seed_pack", "git_history"],
                    choices=["pipeline_build", "seed_pack", "git_history"],
                    help="where records come from; pipeline_build is third-party model output, seed_pack and git_history were written in this repo")
    args = ap.parse_args(argv)

    ws, backend = Path(args.workspace), Path(args.backend)
    out = Path(args.out) if args.out else ws / "training"
    out.mkdir(parents=True, exist_ok=True)
    scrub = Scrubber(env_secrets(backend))

    records: List[dict] = []
    if "pipeline_build" in args.sources:
        for p in load_projects(ws):
            if not args.no_units:
                records.extend(unit_build_records(p))
            records.extend(gate_failure_records(p))
            records.extend(repair_records(p))
            records.append(outcome_record(p))
        records.extend(jules_fix_records(backend / "data" / "jules_fixes.jsonl"))
    if "seed_pack" in args.sources:
        records.extend(seed_pack_records(backend))
    if "git_history" in args.sources:
        records.extend(git_fix_records(backend.parent.parent))

    seen, kept = set(), []
    for r in records:
        if args.only_quality and r["meta"].get("quality") not in args.only_quality:
            continue
        for m in r["messages"]:
            m["content"] = scrub(m["content"])
        h = hashlib.sha1(json.dumps(r["messages"], sort_keys=True).encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        r["meta"]["id"] = h[:16]
        kept.append(r)

    files = {"all": out / "prosper-2b.jsonl", "train": out / "prosper-2b.train.jsonl", "val": out / "prosper-2b.val.jsonl"}
    with files["all"].open("w") as fa, files["train"].open("w") as ft, files["val"].open("w") as fv:
        for r in kept:
            line = json.dumps(r, ensure_ascii=False) + "\n"
            fa.write(line)
            (fv if split_of(str(r["meta"].get("project", r["meta"]["id"]))) == "val" else ft).write(line)
    if args.json:
        (out / "prosper-2b.json").write_text(json.dumps(kept, ensure_ascii=False))

    chars = sum(len(m["content"]) for r in kept for m in r["messages"])
    manifest = {
        "records": len(kept),
        "by_source": Counter(r["meta"].get("source", "?") for r in kept),
        "by_type": Counter(r["meta"]["type"] for r in kept),
        "by_quality": Counter(r["meta"].get("quality", "?") for r in kept),
        "by_outcome": Counter(r["meta"].get("outcome", "?") for r in kept),
        "by_platform": Counter(r["meta"].get("platform", "?") for r in kept),
        "approx_tokens": chars // 4,
        "redactions": scrub.count,
        "files": {k: str(v) for k, v in files.items()},
        "note": "Third-party model outputs are inside this data; check provider terms before training on it.",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=dict))
    print(json.dumps(manifest, indent=2, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
