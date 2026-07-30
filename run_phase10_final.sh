#!/bin/bash
set -e

cd /home/prosper/Desktop/Prosper

declare -a MMO_GAMES=(
  '{"description": "A fantasy MMORPG with guilds, real-time combat, and a player-driven economy", "max_players": 100, "features": ["guilds", "combat", "economy", "crafting", "pvp"]}'
  '{"description": "A sci-fi space MMO with faction warfare, mining, and ship customization", "max_players": 200, "features": ["factions", "mining", "ships", "trade", "warfare"]}'
  '{"description": "A survival MMO where players build bases and fight for territory", "max_players": 50, "features": ["building", "survival", "territory", "clans", "raids"]}'
  '{"description": "A pirate MMO with naval combat, island conquest, and treasure hunting", "max_players": 80, "features": ["ships", "combat", "islands", "treasure", "guilds"]}'
  '{"description": "A modern city builder MMO where players collaborate to grow a shared city", "max_players": 150, "features": ["building", "economy", "politics", "transport", "utilities"]}'
)

# We'll run 5 times as per the phase
for run in {1..5}; do
  echo "=== Phase 10 Run $run ==="
  declare -a MMO_JOB_IDS

  for game in "${MMO_GAMES[@]}"; do
    echo "--- MMO Build ---"
    # Try both possible route paths
    RESPONSE=$(curl -s -X POST http://localhost:8000/game-conductor/mmo/build \
      -H "Content-Type: application/json" \
      -d "$game" 2>/dev/null)

    if echo "$RESPONSE" | python3 -c "import sys,json; json.load(sys.stdin)" 2>/dev/null; then
      echo "$RESPONSE" | python3 -m json.tool
      JOB_ID=$(echo "$RESPONSE" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('job_id',d.get('id','none')))" 2>/dev/null)
      MMO_JOB_IDS+=("$JOB_ID")
    else
      echo "Route not found — trying alternate path"
      RESPONSE=$(curl -s -X POST http://localhost:8000/conductor/start \
        -H "Content-Type: application/json" \
        -d "$game")
      echo "$RESPONSE" | python3 -m json.tool
      JOB_ID=$(echo "$RESPONSE" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('job_id',d.get('id','none')))" 2>/dev/null)
      MMO_JOB_IDS+=("$JOB_ID")
    fi

    # Watch logs for parallel system startup — this is the showpiece
    echo "--- Backend logs (last 20 lines) ---"
    tail -20 data/backend.log
    sleep 10
  done

  # Poll MMO jobs with max 20 attempts (as per note)
  for JOB_ID in "${MMO_JOB_IDS[@]}"; do
    if [ "$JOB_ID" = "none" ] || [ -z "$JOB_ID" ]; then
      continue
    fi
    echo "--- Polling MMO job: $JOB_ID ---"
    for attempt in $(seq 1 20); do
      RESULT=$(curl -s "http://localhost:8000/game-conductor/mmo/status/$JOB_ID" 2>/dev/null || \
               curl -s "http://localhost:8000/conductor/$JOB_ID" 2>/dev/null)
      STATUS=$(echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','unknown'))" 2>/dev/null)
      echo "Attempt $attempt: $STATUS"
      if [ "$STATUS" = "complete" ] || [ "$STATUS" = "done" ] || [ "$STATUS" = "failed" ]; then
        echo "$RESULT" | python3 -m json.tool
        break
      fi
      sleep 15
    done
  done

  echo "=== Completed Phase 10 Run $run ==="
done

echo "Phase 10 completed all 5 runs"