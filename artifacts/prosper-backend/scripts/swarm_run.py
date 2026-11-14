#!/usr/bin/env python3
"""Run a list of build specs against a live Prosper server, N at a time, and record each build's outcome.

  python scripts/swarm_run.py [--specs /workspace/swarm/specs.json] [--parallel 10] [--limit 200] [--state /workspace/swarm/state.json]

Resumable: state.json maps spec index -> {pid, submitted, outcome, ...}; a rerun skips finished specs and keeps watching unfinished ones.
Outcome comes from the conductor's own event log (conductor/state.db, read-only):
  passed   the last browser.play verdict is "playable"
  failed   Jules gave up (repair.done repaired=false twice) or the build died with no further events for --stall minutes
  timeout  still running after --max-hours
Server needs PROSPER_LLM_USAGE_LOG so scripts/prelaunch_bench.py report / the swarm report can attribute provider calls to builds.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import time
import urllib.request
from pathlib import Path

API = os.getenv("PROSPER_API", "http://127.0.0.1:8000")
DB = os.getenv("PROSPER_CONDUCTOR_DB", "/workspace/conductor/state.db")


def api_start(spec: dict) -> str:
    secret = Path("/tmp/prosper_secret").read_text().strip() if Path("/tmp/prosper_secret").exists() else os.getenv("PROSPER_SECRET_KEY", "")
    body = {k: v for k, v in spec.items() if not k.startswith("_")}
    req = urllib.request.Request(API + "/api/conductor/start", json.dumps(body).encode(), {"X-Prosper-Secret": secret, "Content-Type": "application/json"})
    # template builds judge framings inside the request (21 min on aa01), so wait long
    return json.load(urllib.request.urlopen(req, timeout=float(os.getenv("PROSPER_START_TIMEOUT", "3600"))))["project_id"]


def events(pid: str) -> list:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
    try:
        return con.execute("select kind,payload,created_at from events where project_id=? order by id", (pid,)).fetchall()
    finally:
        con.close()


def idle(last: float, gaps: list) -> float:
    """Seconds since `last` in which this runner (and so the container) was up. A reboot
    stops every build, and the quiet that follows is not a stalled build."""
    now = time.time()
    down = sum(max(0.0, min(b, now) - max(a, last)) for a, b in gaps)
    return max(0.0, now - last - down)


def judge(pid: str, stall_s: float, since: float = 0.0, gaps: list = ()) -> dict:
    # a resubmitted spec keeps its project id, so events from an earlier attempt must not count
    ev = [e for e in events(pid) if time.mktime(time.strptime(e[2], "%Y-%m-%d %H:%M:%S")) - time.timezone >= since]
    if not ev:
        return {"state": "running", "last": 0}
    plays = [json.loads(p).get("verdict") for k, p, _ in ev if k == "browser.play"]
    gave_up = sum(1 for k, p, _ in ev if k == "repair.done" and not json.loads(p).get("repaired"))
    jules = sum(1 for k, _, _ in ev if k == "repair.round")
    regens = sum(1 for k, p, _ in ev if k == "browser.play" and json.loads(p).get("verdict") != "playable")
    last = time.mktime(time.strptime(ev[-1][2], "%Y-%m-%d %H:%M:%S")) - time.timezone      # created_at is UTC
    info = {"jules_rounds": jules, "failed_plays": regens, "events": len(ev), "last": last}
    if plays and plays[-1] == "playable":
        return {**info, "state": "passed"}
    if ev[-1][0] == "build.failed" and time.time() - last > 300:
        # the build ended: units were never approved after the regen rounds, and nothing (no Jules round) followed
        why = (json.loads(ev[-1][1]).get("error") or "build failed")[:120]
        return {**info, "state": "failed", "why": why}
    if gave_up >= 2 or (gave_up and idle(last, gaps) > stall_s):
        return {**info, "state": "failed", "why": "jules gave up"}
    if idle(last, gaps) > stall_s:
        return {**info, "state": "failed", "why": f"no events for {int(stall_s / 60)} min"}
    return {**info, "state": "running"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default="/workspace/swarm/specs.json")
    ap.add_argument("--parallel", type=int, default=10)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--state", default="/workspace/swarm/state.json")
    ap.add_argument("--stall", type=float, default=100, help="minutes without any event before a build counts as dead")
    ap.add_argument("--max-hours", type=float, default=6)
    ap.add_argument("--holdout", default="/workspace/swarm/holdout.json",
                    help="spec indices reserved for the final benchmark run; skipped unless --only-holdout")
    ap.add_argument("--only-holdout", action="store_true")
    a = ap.parse_args()
    specs = json.loads(Path(a.specs).read_text())[: a.limit]
    sp = Path(a.state)
    st = json.loads(sp.read_text()) if sp.exists() else {}
    prog = sp.with_name("progress.json")
    alive, gapf = sp.with_name("alive"), sp.with_name("gaps.json")
    gaps = json.loads(gapf.read_text()) if gapf.exists() else []
    if alive.exists():
        last_up = float(alive.read_text() or 0)
        if time.time() - last_up > 120:                  # the runner was not running: container reboot or a restart
            gaps.append([last_up, time.time()])
            gapf.write_text(json.dumps(gaps))

    hold = set(json.loads(Path(a.holdout).read_text())) if a.holdout and Path(a.holdout).is_file() else set()

    def allowed(n: int) -> bool:
        return (n in hold) if a.only_holdout else (n not in hold)

    def save():
        sp.write_text(json.dumps(st, indent=1))
        done = [v for v in st.values() if v.get("outcome")]
        prog.write_text(json.dumps({"total": len(specs), "submitted": len(st), "finished": len(done),
                                    "passed": sum(1 for v in done if v["outcome"] == "passed"),
                                    "failed": sum(1 for v in done if v["outcome"] != "passed"),
                                    "in_flight": len(st) - len(done), "at": time.strftime("%H:%M:%S")}))
    from concurrent.futures import ThreadPoolExecutor
    pool, pending, asked = ThreadPoolExecutor(10), {}, {}
    while True:
        running = [i for i, v in st.items() if not v.get("outcome")]
        for i in running:
            v = st[i]
            j = judge(v["pid"], a.stall * 60, v["submitted"] - 10, gaps)
            v.update({k: j[k] for k in ("jules_rounds", "failed_plays", "events") if k in j})
            if time.time() - v["submitted"] > a.max_hours * 3600 and j["state"] == "running":
                j = {**j, "state": "timeout"}
            if j["state"] != "running":
                v.update(outcome=j["state"], why=j.get("why", ""), seconds=round(time.time() - v["submitted"]))
                print(time.strftime("%H:%M:%S"), f"#{i}", v["title"], "->", v["outcome"], v.get("why", ""), f"jules={v.get('jules_rounds')}", f"{v['seconds'] // 60}m", flush=True)
        running = [i for i, v in st.items() if not v.get("outcome")]
        # /start answers only after the planning calls, so submit the missing builds side by side, not one after another
        draining = sp.with_name("drain").exists()      # touch <state dir>/drain to let builds in flight finish without starting new ones (e.g. before a server restart)
        want = [] if draining else [n for n in range(len(specs)) if str(n) not in st and n not in pending and allowed(n)][: max(0, a.parallel - len(running) - len(pending))]
        for n in want:
            asked[n] = time.time()     # before the request: a template build finishes inside the request, so its events predate the reply
            pending[n] = pool.submit(api_start, specs[n])
        for n, fut in list(pending.items()):
            if not fut.done():
                continue
            del pending[n]
            try:
                pid = fut.result()
            except Exception as e:
                print("submit failed:", n, e, flush=True)
                time.sleep(5)
                continue
            st[str(n)] = {"pid": pid, "title": specs[n]["title"], "family": specs[n].get("_family"), "size": specs[n].get("_size"), "submitted": asked.pop(n, time.time())}
            running.append(str(n))
            print(time.strftime("%H:%M:%S"), f"#{n} submitted", pid, specs[n]["title"], flush=True)
            save()
        save()
        alive.write_text(str(time.time()))
        if not any(str(n) not in st and allowed(n) for n in range(len(specs))) and not running and not pending:
            print("ALL DONE", json.loads(prog.read_text()), flush=True)
            return
        time.sleep(30)


if __name__ == "__main__":
    main()
