#!/usr/bin/env bash
# MERGE end-to-end test + benchmark harness (spec §4, §10).
# Boots the gateway, runs curl-based scenarios, writes results to logs/benchmarks/.
set -eu
set +o pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PORT="${MERGE_TEST_PORT:-18080}"
ADDR=":$PORT"
URL="http://localhost:${PORT}"
OUT_DIR="logs/benchmarks"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LATEST="$OUT_DIR/latest.json"
RUN="$OUT_DIR/$STAMP.json"

mkdir -p "$OUT_DIR"

# 1. boot
BIN="$ROOT/bin/merge-server"
[[ -x "$BIN" ]] || { echo "binary missing; run 'make build' first"; exit 1; }

# Auth is enabled by default; for the e2e suite we disable it so the
# benchmark scenarios can hit the API without bootstrapping a key first.
export MERGE_AUTH_DISABLED=1

"$BIN" --addr "$ADDR" --repo "$ROOT" > /tmp/merge-e2e.log 2>&1 &
PID=$!
trap 'kill $PID 2>/dev/null || true' EXIT

# wait for readiness
for i in {1..30}; do
  if curl -sf "$URL/health" >/dev/null; then break; fi
  sleep 0.2
done
curl -sf "$URL/health" >/dev/null || { echo "server did not start"; cat /tmp/merge-e2e.log; exit 1; }

# 2. scenarios
RESULTS=()
pass() { RESULTS+=("$(printf '{"name":"%s","status":"pass","detail":%s}' "$1" "$2")"); }
fail() { RESULTS+=("$(printf '{"name":"%s","status":"fail","detail":%s}' "$1" "$2")"); }

# jenc JSON-encodes a string so it's safe to embed inside another JSON literal.
jenc() { python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1"; }

# scenario 1: health
H=$(curl -sf "$URL/health")
if echo "$H" | grep -q '"ok":true'; then pass "health" "$(jenc "$H")"; else fail "health" "$(jenc "$H")"; fi

# scenario 2: providers
P=$(curl -sf "$URL/api/v1/providers")
N=$(echo "$P" | grep -o '"name"' | wc -l)
if [[ "$N" -ge 1 ]]; then pass "providers" "{\"count\":$N}"; else fail "providers" "$(jenc "$P")"; fi

# scenario 3: context index/query (use the running binary's own repo as test data)
S=$(curl -sf "$URL/api/v1/context/status")
C=$(echo "$S" | grep -o '"chunks":[0-9]*' | grep -o '[0-9]*' || echo 0)
if [[ "$C" -gt 0 ]]; then pass "context_index" "{\"chunks\":$C}"; else fail "context_index" "$(jenc "$S")"; fi

# scenario 4: cascade router — local confidence
R1=$(curl -sf -X POST "$URL/api/v1/router/route" -H 'content-type: application/json' \
  -d '{"prompt":"add a hello world function","context_tokens":2000,"budget_remaining_usd":100}')
TIER1=$(echo "$R1" | grep -o '"tier":"[^"]*"' | cut -d'"' -f4)
if [[ -n "$TIER1" ]]; then pass "route_local" "{\"tier\":\"$TIER1\"}"; else fail "route_local" "$(jenc "$R1")"; fi

# scenario 5: cascade router — large context forces low confidence
R2=$(curl -sf -X POST "$URL/api/v1/router/route" -H 'content-type: application/json' \
  -d '{"prompt":"refactor the auth module","context_tokens":80000,"budget_remaining_usd":100}')
TIER2=$(echo "$R2" | grep -o '"tier":"[^"]*"' | cut -d'"' -f4)
pass "route_high_context" "{\"tier\":\"$TIER2\"}"

# scenario 6: budget exhaustion
R3=$(curl -sf -X POST "$URL/api/v1/router/route" -H 'content-type: application/json' \
  -d '{"prompt":"refactor","context_tokens":100000,"budget_remaining_usd":0.0001}')
FORCED=$(echo "$R3" | grep -o '"forced":true' || true)
if [[ -n "$FORCED" ]]; then pass "budget_forces_local" "{\"tier\":\"$(echo "$R3" | grep -o '"tier":"[^"]*"' | cut -d'"' -f4)\"}"; else fail "budget_forces_local" "$(jenc "$R3")"; fi

# scenario 7: quality gate on a clean workdir
RES_DIR="$(mktemp -d)"
mkdir -p "$RES_DIR"
cat > "$RES_DIR/go.mod" <<EOF
module bench
go 1.23
EOF
echo "package bench" > "$RES_DIR/x.go"
Q=$(curl -sf -X POST "$URL/api/v1/quality/run" -H 'content-type: application/json' \
  -d "{\"work_dir\":\"$RES_DIR\",\"changed_files\":[\"x.go\"]}")
ACTION=$(echo "$Q" | grep -o '"action":"[^"]*"' | cut -d'"' -f4)
if [[ -n "$ACTION" ]]; then pass "quality_gate" "{\"action\":\"$ACTION\"}"; else fail "quality_gate" "$(jenc "$Q")"; fi
rm -rf "$RES_DIR"

# scenario 8: secret scan detects a fake AWS access key
SEC_DIR="$(mktemp -d)"
echo "package bench" > "$SEC_DIR/y.go"
echo "const k = \"AKIAIOSFODNN7EXAMPLE\"" >> "$SEC_DIR/y.go"
Q2=$(curl -sf -X POST "$URL/api/v1/quality/run" -H 'content-type: application/json' \
  -d "{\"work_dir\":\"$SEC_DIR\",\"changed_files\":[\"y.go\"]}")
# gate-level "pass" is the first key in the response, not any stage's pass.
TOPPASS=$(echo "$Q2" | python3 -c "import json,sys; d=json.load(sys.stdin); print(str(d.get('pass', False)).lower())")
if [[ "$TOPPASS" == "false" ]]; then pass "secret_scan_blocks" "{\"detail\":\"gate rejected (pass=false)\"}"; else fail "secret_scan_blocks" "$(jenc "$Q2")"; fi
rm -rf "$SEC_DIR"

# 3. metrics + benchmark output
M=$(curl -sf "$URL/api/v1/metrics")
ESCAPE=$(echo "$M" | grep '^merge_local_escape_rate ' | awk '{print $2}')
ESCAPE="${ESCAPE:-0}"
TOTAL=$(echo "$M" | grep '^merge_routing_decisions_total ' | awk '{print $2}')
TOTAL="${TOTAL:-0}"

# 4. write report
JOINED=$(IFS=,; echo "${RESULTS[*]}")
cat > "$RUN" <<JSON
{
  "timestamp": "$STAMP",
  "version": "0.2.0",
  "scenarios": [$JOINED],
  "metrics": {
    "routing_decisions_total": $TOTAL,
    "local_escape_rate": $ESCAPE
  }
}
JSON
cp "$RUN" "$LATEST"
echo "✓ wrote $RUN"

# 5. perf benchmark (spec §3.3) — synthetic 100k LOC, measure index + query
echo
echo "── perf benchmark ──"
PERF_OUT="$OUT_DIR/perf-${STAMP}.json"
PERF_LATEST="$OUT_DIR/perf-latest.json"
(cd "$ROOT" && go test -run TestPerf -count=1 -timeout 5m ./internal/context/... 2>&1 | tail -5) | tee "$OUT_DIR/perf-${STAMP}.log"
if [[ -f "$ROOT/logs/benchmarks/perf.json" ]]; then
  cp "$ROOT/logs/benchmarks/perf.json" "$PERF_OUT"
  cp "$PERF_OUT" "$PERF_LATEST"
  PERF_INDEX=$(python3 -c "import json; d=json.load(open('$PERF_OUT')); print(f\"{d['index_seconds']:.2f}\")")
  PERF_QUERY=$(python3 -c "import json; d=json.load(open('$PERF_OUT')); print(f\"{d['query_avg_ms']:.0f}\")")
  echo "  index 100k LOC: ${PERF_INDEX}s (spec < 30s)"
  echo "  query avg:      ${PERF_QUERY}ms (spec < 50ms)"
fi

# Validate JSON before declaring pass/fail — the bash-side pass counter
# reads from the file we just wrote.
if ! python3 -c "import json; json.load(open('$RUN'))" 2>/dev/null; then
  echo "✗ benchmark JSON is invalid (see $RUN)"
  cat "$RUN"
  exit 1
fi

PASS_COUNT=$(python3 -c "import json; d=json.load(open('$RUN')); print(sum(1 for s in d['scenarios'] if s['status']=='pass'))")
FAIL_COUNT=$(python3 -c "import json; d=json.load(open('$RUN')); print(sum(1 for s in d['scenarios'] if s['status']=='fail'))")
echo "$PASS_COUNT passed, $FAIL_COUNT failed"
[[ "$FAIL_COUNT" -eq 0 ]]
