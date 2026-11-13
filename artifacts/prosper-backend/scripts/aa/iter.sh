#!/bin/bash
# iter.sh <tag> <ids>: sync the runtime into the templates, rebuild those briefs through the running server, measure.
cd "$(dirname "$0")/../.." && scripts/aa/sync_runtime.sh >/dev/null
. /tmp/pv/bin/activate 2>/dev/null; set -a; . ./.env; set +a; export NODE_PATH=$(npm root -g)
timeout 1500 python scripts/aa/aa_batch.py --ids "$2" --tag "$1" --max-hours 0.4 2>&1 | grep -E "^aa[0-9]|^AA "
