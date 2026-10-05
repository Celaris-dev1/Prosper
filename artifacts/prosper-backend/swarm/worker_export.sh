#!/bin/bash
# Pack this worker's results (outcomes, usage log summary, training records) into swarm/results/<name>/ and push them to the CURRENT branch.
# No keys are in these files: the exporter scrubs env values and token shapes. Run it every hour or so and when the worker finishes.
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"
D=/workspace/swarm; NAME=$(sed -n 1p $D/worker.conf)
OUT="$BACKEND/swarm/results/$NAME"; mkdir -p "$OUT"
. "${PROSPER_VENV:-/tmp/pv}/bin/activate"; cd "$BACKEND"
cp $D/state.json $D/progress.json $D/sync.json "$OUT/" 2>/dev/null
cp $D/run.log "$OUT/run.log" 2>/dev/null
tail -c 20000000 /workspace/llm_usage.jsonl 2>/dev/null | gzip > "$OUT/llm_usage.jsonl.gz"
python scripts/export_training_set.py --workspace /workspace --out "$OUT/training" >/dev/null 2>&1 && gzip -f "$OUT"/training/*.jsonl && rm -f "$OUT"/training/*.json
ls -la "$OUT"
cd "$(git rev-parse --show-toplevel)" && git add -f "artifacts/prosper-backend/swarm/results/$NAME" && git commit -q -m "swarm results: $NAME" && git push -u origin HEAD
