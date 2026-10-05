#!/bin/bash
# Idempotent. First call: bash swarm/ensure.sh <worker-name> <specs-file>   Later calls: bash swarm/ensure.sh
# Brings the server and the runner back after the container was reset, and re-queues builds that were in flight.
# The body is a function so bash parses all of it before sync.sh can merge a new copy of this file.
main() {
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"
D=/workspace/swarm; mkdir -p $D
if [ -n "$1" ]; then printf '%s\n%s\n' "$1" "$(cd "$(dirname "$2")" && pwd)/$(basename "$2")" > $D/worker.conf; fi
[ -f $D/worker.conf ] || { echo "first run: bash swarm/ensure.sh <worker-name> <specs-file>"; exit 1; }
NAME=$(sed -n 1p $D/worker.conf); SPECS=$(sed -n 2p $D/worker.conf)
bash "$BACKEND/swarm/sync.sh"      # follow the orchestrator branch and its control file (swarm/control/<name>.json)
alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
NEED=0; [ -f $D/restart.needed ] && NEED=1      # sync.sh merged pipeline code: restart the server on it
if [ $NEED = 1 ] || ! python3 -c 'import socket;socket.create_connection(("127.0.0.1",8000),3)' 2>/dev/null; then
  rm -f $D/restart.needed
  bash "$BACKEND/swarm/restart_server.sh"
  python3 - <<P
import json
f="$D/state.json"
try:
    s=json.load(open(f)); json.dump({k:v for k,v in s.items() if v.get("outcome")},open(f,"w"),indent=1)
except Exception: pass
P
  alive $D/runner.pid && kill "$(cat $D/runner.pid)" 2>/dev/null; sleep 1
fi
if ! alive $D/runner.pid; then
  nohup bash -c "echo \$\$ > $D/runner.pid; cd $BACKEND; . \${PROSPER_VENV:-/tmp/pv}/bin/activate; exec python scripts/swarm_run.py --specs $SPECS --state $D/state.json --limit 1000 --parallel \${SWARM_PARALLEL:-10} >> $D/run.log 2>&1" > /dev/null 2>&1 &
  sleep 2
fi
echo "worker=$NAME specs=$SPECS"; cat $D/progress.json 2>/dev/null; echo
}
main "$@"; exit $?
