#!/usr/bin/env python3
"""Pass-rate harness — the measurable spine of the reliability goal.

Reads the conductor state DB and measures, per project and in aggregate:
  - how many client gameplay units shipped *playable* (approved) vs. stubbed / failed
  - how many regen rounds each unit consumed (0 = pass on round 1)
  - what fraction of gameplay units converged (empty -> real) within the regen cap

Run from the backend dir:
  python3 tools/pass_rate.py [project_id...]   (omit to aggregate ALL finished projects)
"""
import sqlite3
import json
import sys
import os
from collections import Counter, defaultdict

DB = os.path.join("data", "conductor", "conductor", "state.db")

# States that count as "shipped a playable unit" at the unit level.
PLAYABLE = {"approved", "auto_approved"}
# States that mean the unit did NOT converge to playable.
NOT_PLAYABLE = {"failed", "rejected", "awaiting_review", "pending"}


def main():
    if not os.path.exists(DB):
        print(f"no db at {DB}"); sys.exit(1)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row

    only = sys.argv[1:]
    if only:
        q = ",".join("?" * len(only))
        projects = [r[0] for r in c.execute(f"SELECT DISTINCT project_id FROM units WHERE project_id IN ({q})", only)]
    else:
        projects = [r[0] for r in c.execute("SELECT DISTINCT project_id FROM units")]

    # Client gameplay units are the reliability-relevant population.
    rows = c.execute(
        "SELECT unit_id, body_json, state, project_id, patch_rounds FROM units"
    ).fetchall()

    per_project = defaultdict(lambda: {"playable": 0, "not_playable": 0, "regen_rounds": 0, "client": 0, "units": 0})
    client_by_project = defaultdict(list)
    round_histogram = Counter()
    stub_not_playable = Counter()

    for r in rows:
        if r["project_id"] not in projects:
            continue
        body = {}
        if r["body_json"]:
            try:
                body = json.loads(r["body_json"])
            except Exception:
                body = {}
        layer = body.get("platform_layer", "")
        is_client = layer == "client"
        pp = per_project[r["project_id"]]
        pp["units"] += 1

        # Count regen rounds from the event trail. None = never started (blocked
        # on a parked dependency) — not part of any round, excluded from stats.
        regen_rounds = _regen_rounds(c, r["project_id"], r["unit_id"])
        if regen_rounds is not None:
            round_histogram[regen_rounds] += 1
            pp["regen_rounds"] += regen_rounds

        if is_client:
            pp["client"] += 1
            client_by_project[r["project_id"]].append((r["unit_id"], r["state"], regen_rounds))
            if r["state"] in PLAYABLE:
                pp["playable"] += 1
            else:
                pp["not_playable"] += 1
                stub_not_playable[r["state"]] += 1

    # Aggregate
    tot = Counter()
    agg_player_total = agg_player_ok = agg_player_rounds = 0
    print("=" * 70)
    print("PASS-RATE HARNESS  (client gameplay units only)")
    print("=" * 70)
    for pid in sorted(per_project, key=lambda x: per_project[x]["client"], reverse=True):
        pp = per_project[pid]
        if pp["client"] == 0:
            continue
        rate = (pp["playable"] / pp["client"]) * 100 if pp["client"] else 0
        print(f"\n[{pid}] {pp['client']} client units | playable {pp['playable']}/{pp['client']} = {rate:.0f}% | regen rounds total {pp['regen_rounds']}")
        for uid, st, rr in client_by_project[pid]:
            mark = "OK" if st in PLAYABLE else "STUB"
            rlbl = "r-" if rr is None else f"r{rr}"
            print(f"    {mark} {st:15s} {rlbl:4s} {uid}")
        tot[pid] = rate
        agg_player_total += pp["client"]
        agg_player_ok += pp["playable"]
        agg_player_rounds += pp["regen_rounds"]

    agg_rate = (agg_player_ok / agg_player_total * 100) if agg_player_total else 0
    print("\n" + "=" * 70)
    print(f"AGGREGATE: {agg_player_ok}/{agg_player_total} client units playable = {agg_rate:.0f}%")
    print(f"regen rounds spent: {agg_player_rounds}  |  first-pass (r0): {round_histogram.get(0,0)}")
    print(f"client not-playable by state: {dict(stub_not_playable)}")
    c.close()


def _regen_rounds(c, pid, uid):
    """Count unit.start events for a unit = number of build attempts (rounds) it took.
    round index = attempts - 1, so a first-pass pass = 0 regen rounds.
    A unit that never started (blocked on a parked dependency) returns None."""
    try:
        n = c.execute(
            "SELECT COUNT(*) FROM events WHERE project_id=? AND unit_id=? AND kind='unit.start'",
            (pid, uid),
        ).fetchone()[0]
    except Exception:
        n = 0
    return None if n == 0 else n - 1


if __name__ == "__main__":
    main()
