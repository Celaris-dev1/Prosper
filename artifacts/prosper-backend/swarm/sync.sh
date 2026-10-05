#!/bin/bash
# Orchestration over git. Called by ensure.sh on every tick, so a worker follows the main session without being told.
#   1. fetches the orchestrator branch and merges it (a conflict is aborted and reported, never forced)
#   2. if pipeline code changed, flags a server restart for ensure.sh (builds in flight are lost and resubmitted)
#   3. applies swarm/control/<worker>.json: drain, export_seq, note
#   4. writes $SWARM_DIR/sync.json, which worker_export.sh packs into swarm/results/<name>/
# No keys are read or written here.
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"
D=${SWARM_DIR:-/workspace/swarm}
[ -f "$D/worker.conf" ] || exit 0
NAME=$(sed -n 1p "$D/worker.conf")
ORCH=${SWARM_ORCH_BRANCH:-claude/prosper-repo-review-hpn2d2}
cd "$BACKEND" || exit 0
STATUS=up-to-date
if git fetch -q origin "$ORCH" 2>/dev/null; then
  if ! git merge-base --is-ancestor "origin/$ORCH" HEAD 2>/dev/null; then
    BEFORE=$(git rev-parse HEAD)
    if git merge -q --no-edit "origin/$ORCH" >/dev/null 2>&1; then
      STATUS=merged
      if git diff --name-only "$BEFORE" HEAD | grep -qE '^artifacts/prosper-backend/(conductor|core|scripts|main\.py|swarm/restart_server\.sh)'; then
        touch "$D/restart.needed"; STATUS=merged+restart
      fi
    else
      git merge --abort 2>/dev/null; STATUS=merge-conflict
    fi
  fi
else
  STATUS=fetch-failed
fi
CTL="$BACKEND/swarm/control/$NAME.json"
python3 - "$CTL" "$D" "$NAME" "$STATUS" "$(git rev-parse --short HEAD)" "$ORCH" <<'PY'
import json, os, sys, time
ctl, d, name, status, head, orch = sys.argv[1:7]
c = json.load(open(ctl)) if os.path.exists(ctl) else {}
drain = os.path.join(d, "drain")
if c.get("drain") and not os.path.exists(drain):
    open(drain, "w").close()
if not c.get("drain") and os.path.exists(drain):
    os.remove(drain)
seq_file = os.path.join(d, "export_seq")
seen = open(seq_file).read().strip() if os.path.exists(seq_file) else ""
want = str(c.get("export_seq", ""))
if want and want != seen:
    open(os.path.join(d, "export.needed"), "w").write(want)
json.dump({"worker": name, "head": head, "orchestrator_branch": orch, "status": status,
           "drain": bool(c.get("drain")), "note": c.get("note", ""), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
          open(os.path.join(d, "sync.json"), "w"), indent=1)
print(f"sync: worker={name} head={head} {status}" + (f" note={c['note']}" if c.get("note") else ""))
PY
if [ -f "$D/export.needed" ]; then
  # worker_export.sh pushes the results to this worker's own branch; remember the sequence so it runs once per request
  if bash "$BACKEND/swarm/worker_export.sh" >/dev/null 2>&1; then mv "$D/export.needed" "$D/export_seq"; else rm -f "$D/export.needed"; fi
fi
exit 0
