#!/bin/bash
# (Re)start the Prosper server for the swarm. Kills only the old uvicorn by PID.
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"
for p in $(ps -eo pid,args | awk '/[u]vicorn main:app/ {print $1}'); do kill -9 $p 2>/dev/null; done
sleep 2
cd "$BACKEND" && . "${PROSPER_VENV:-/tmp/pv}/bin/activate"
export PROSPER_DEV_MODE=1 PROSPER_ASSET_GEN=1
export PROSPER_STRONG_PROVIDER=hcn                      # the integration unit uses hcn when HCN_KEY was given
export PROSPER_REPAIR_MODEL=tokenmix/deepseek-v4-pro    # Jules
export PROSPER_REPAIR_KEY_VARS=$(grep -o '^TOKENMIX_JULES_KEY_[0-9]*' .env | paste -sd,)
export PROSPER_REPAIR_RACERS=1 PROSPER_REPAIR_FALLBACK_MODELS=opencode/big-pickle
export PROSPER_LLM_USAGE_LOG=/workspace/llm_usage.jsonl
set -a; . ./.env; set +a
nohup python -m uvicorn main:app --host 127.0.0.1 --port 8000 > /tmp/server.log 2>&1 &
for i in $(seq 1 45); do curl -s -m 2 localhost:8000/health >/dev/null && break; sleep 2; done
echo "server: $(curl -s -m 5 localhost:8000/health | head -c 60)"
