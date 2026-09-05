# Running the Prosper Conductor — Step-by-Step

**Date:** 2026-08-08 (updated 2026-09-04)
**Purpose:** Document exactly how the Prosper Conductor backend is run, how a build is submitted, how to monitor it, and where the output lands. Companion to `MDs/report.md`.
**Environment note:** all paths are **relative to the backend directory**, `artifacts/prosper-backend/`, not the repo root.

---

## 1. Starting the server

> **2026-09-04 update — the start command below is accurate but only with the venv
> interpreter.** The system `python3` (3.14, user site-packages) is **missing
> `sqlalchemy`** and exits immediately with a traceback inside uvicorn's
> `config.load_app()`; it also emits `Stabilization init warning: No module named
> 'sqlalchemy'`. Use the project venv, and note that **plain `nohup ... &` from a
> subshell can fail silently** (no output, exit 1, nothing appended to
> `server.log`) — verify the process with `pgrep -af uvicorn` and a `curl
> /health` after starting.

The Conductor HTTP API is served by uvicorn from the backend directory. From `artifacts/prosper-backend/`:

```bash
cd /home/prosper/Prosper/artifacts/prosper-backend

# Fresh start (kill any old instance first):
pkill -9 -f "uvicorn main:app"
sleep 2

# Start in background (venv interpreter — REQUIRED):
nohup ./venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &
```

Health check:

```bash
curl -s localhost:8000/health
# -> {"status":"healthy","version":"3.2.0",...}
```

> **Version drift (2026-09-04):** `/health` now reports `"version":"5.5.0"`,
> not 3.2.0. The health payload also includes `setup_required`, `cpu`, `ram`,
> `uptime_seconds`, and a `checks` map (sqlite / redis / per-provider LLM key
> presence). On this machine `llm_groq` is the only LLM key present; builds
> route through Fireworks (`deepseek-v4-flash-0731`) per `server.log`.

Every API request must carry the secret header:

```bash
-H "X-Prosper-Secret: prospernwo"
```

---

## 2. Submitting a game build

`POST /api/conductor/start` accepts a short spec (title + description at least 50 chars, target platform, genre):

```bash
curl -s -X POST localhost:8000/api/conductor/start \
  -H "X-Prosper-Secret: prospernwo" -H "Content-Type: application/json" \
  -d '{
    "title": "Verification Gate Test v2",
    "description": "A compact two-dimensional platformer where a character jumps across platforms, collects coins, and avoids hazards with a simple score and lives system, including player movement, physics, collision, and a main menu with start and game-over screens.",
    "platform": "phaser+js",
    "genre": "platformer"
  }'
```

The response returns `job_id` / `project_id` (they are equal), the number of systems, the per-system breakdown (each with `depends_on` reflecting the build DAG), and poll/download URLs:

```json
{
  "job_id": "7b448a28",
  "project_id": "7b448a28",
  "system_count": 6,
  "systems": [ ... ],
  "poll_url": "/api/conductor/status/7b448a28",
  "download_url": "/api/conductor/download/7b448a28",
  "message": "Conductor build started — 6 systems queued"
}
```

> Platform note: `spec.platform` is propagated through decomposition. `phaser+js` is normalized to `phaser` in `service.py:_decompose`; earlier code hard-coded `"godot"` and produced wrong platform labels on units — that was fixed.

---

## 3. Polling build status

```bash
curl -s "localhost:8000/api/conductor/status/7b448a28" -H "X-Prosper-Secret: prospernwo"
```

Response has `progress` (`done`, `total`, `pct`) and one entry per unit with its current state:

```json
{
  "progress": {"done": 1, "total": 6, "pct": 16},
  "units": [
    {"id": "contracts", "status": "approved"},
    {"id": "auth-service", "status": "awaiting_review"},
    ...
  ]
}
```

A unit that fails verification (L1/L2 patch budget exhausted) is now **parked in `awaiting_review`** rather than auto-approved — that is the intentional behavior of the verification-gating fix.

---

## 3.1 Programmatic polling (2026-09-04 addition)

`status` returns `units[].status` (not `state`) with values including
`pending`, `building`, `awaiting_review`, `approved` (terminal-good),
`failed`/`error` (terminal-bad). `progress` counts only *approved* units, so
`pct` lags — a unit at `building` shows nothing in `progress.done`.

The `ss -ltn` port check below matters for polling too: after `pkill -9`, an
old worker can keep serving `/health` and `/api/conductor/status` from the
*old* in-memory state, so a fresh submit can appear to vanish.

A robust completion check is "all units approved" (or any failed), not just
`pct == 100`.

---

## 4. Reading the server log

The full run traces to `server.log` (in the backend directory). Useful patterns:

```bash
# A unit that parsed and built:
[conductor] Unit contracts: attempt 1/3, 310 chars, ~77 tokens

# L1 / L2 verification ran:
🔍 Running L1 verification for unit contracts
🔍 Running L2 verification for unit contracts

# A unit that could NOT be fixed within patch budget:
❌ Unit auth-service exhausted L1 patch budget (3 attempts)

# The gate decision (post-fix):
[gate] unit contracts verification meets tier 1
[gate] unit auth-service has no verification record -> not auto-approvable
[gate] non-interactive run, unit auth-service parked in AWAITING_REVIEW for operator review via UI
```

To watch a build live (stop when it completes):

```bash
tail -f server.log | grep -E "gate\]|exhausted.*patch budget|build.completed"
```

---

## 5. Where the output lands

The conductor workspace resolves to `data/conductor` **relative to the backend dir**. This is the single most confusing thing to get right.

- **State database:** `artifacts/prosper-backend/data/conductor/conductor/state.db`
  - tables: `projects`, `units`, `events`, `contract_change_requests`
- **Generated game files per project:** `artifacts/prosper-backend/data/conductor/projects/<project_id>/units/<unit_id>/...`
  - e.g. a `game-frontend` unit → real Phaser `.js` files; an `auth-service` unit → real Python; `infra-docker` → `docker-compose.yml` + Dockerfiles.
  - contracts for a project: `.../projects/<id>/contracts/`
- **Verification records:** `artifacts/prosper-backend/data/verification/<unit_id>/<input_hash>.json`
  - Contains per-level verdicts (`PASS`/`FAIL`/`ADVISORY_FAIL`) and per-check evidence.

Why "data/conductor"? `conductor/cli.py:_workspace()` returns `Path(os.environ.get("PROSPER_WORKSPACE", "/workspace"))` and the running server uses a workspace that resolves to `data/conductor`. There are **multiple stale `state.db` files** in the tree (e.g. `backend/conductor/state.db`, `backend/prosper_workspace/conductor/state.db`) — only `data/conductor/conductor/state.db` is live. Always `cd` into the backend dir before inspecting.

Inspect a build's DB state:

```bash
python3 -c "
import sqlite3, json
db=sqlite3.connect('data/conductor/conductor/state.db')
db.row_factory=sqlite3.Row
for r in db.execute(\"SELECT unit_id,state FROM units WHERE project_id='<PID>'\").fetchall():
    print(r['unit_id'], r['state'])
"
```

---

## 6. Key moving parts (for reference)

- **`service.py`** — `ConductorService.start_build()` decomposes the spec into a `ProjectPlan`, persists it, and launches `_run_build()` (a `BuildQueue`) in a background task. `_decompose` propagates `spec.platform`.
- **`builder.py`** — `UnitBuilder.build()` prompts the LLM, parses JSON + `=== FILE: … === ... === END FILE ===` blocks, writes files to disk, runs L1 (mechanical) and L2 (sandboxed tests), then the CC5 verification pipeline. Returns a `UnitBuildResult` carrying `verification_record` and `tier`.
- **`gate.py`** — human/autonomy checkpoint. Post-fix, the non-interactive (server) path approves only on verification evidence.
- **`queue.py`** — drives the DAG; picks units whose dependencies are `APPROVED`; calls the gate; persists end state; honors the park decision.
- **`state_machine.py`** — `transition()` is the only sanctioned way to change unit state; enforces `AWAITING_REVIEW → APPROVED` only with an approving record, and requires L3 PASS for tier ≥ 2.
- **`verification_wiring.py`** — L1/L2 with patch budgets; L3/L4 exist but `run_post_merge_verification` currently has **no callers**.
- **`verify_l2.py`** — post-fix, unsupported-language / no-test-file cases yield `ADVISORY_FAIL`; genuine test failures yield `FAIL`.

---

## 7. Restarting cleanly after a code fix

Because uvicorn loads code at startup, after editing any `conductor/*.py` the server must be restarted:

```bash
pkill -9 -f "uvicorn main:app"
sleep 2
nohup python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &
sleep 4
curl -s localhost:8000/health
```

Confirm the port is actually free before starting (an old worker can hold it and keep the *old* code live, which makes changes look like they "didn't apply"):

```bash
ss -ltn | grep 8000   # wants to be empty before starting
```

> **2026-09-04:** confirmed this still bites — after `pkill -9` a stale worker
> kept answering `/health` until the port check was honored. Also note the
> repo-root `start_prosper.sh` exists as an alternative launcher, but it
> re-installs deps into the venv on every run and overrides several
> `PROSPER_*` env paths; the direct uvicorn commands above remain the
> minimal, documented path.

Also verified working 2026-09-04, end to end: venv start → `/health` 200 →
`POST /api/conductor/start` (three.js 3D-arcade spec) → job `4fb48d91`
decomposed into 6 systems with `depends_on` DAG, `platform` propagated
correctly.