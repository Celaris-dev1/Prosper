# Prosper swarm workers

Run the 2D benchmark and training-data builds on several Claude Code sessions at once. One machine saturates at about 10 builds (4 cores, load 10); each extra session is another machine with its own CPU and its own slice of the API keys.

| Machine | Specs file | Builds |
|---|---|---|
| Main session (already running) | `swarm/specs/batch1.json` | 200 |
| Worker A | `swarm/specs/batch2-a.json` | 147 |
| Worker B | `swarm/specs/batch2-b.json` | 148 |

The spec files are fixed and committed, so the three machines never build the same game. Each spec has a stable project id, so a rerun after a reset resumes rather than duplicating.

## Keys never go in git

Keys reach a worker as **environment variables** only. Set them as secrets in the environment the worker session uses (Claude Code on the web: Environment settings, then secrets), or `export` them in the session before setup. Nothing under `swarm/` contains a key, and `.env` is gitignored.

| Variable | Contents | Used for |
|---|---|---|
| `MISTRAL_KEYS` | comma-separated Mistral keys | main model (`codestral-latest`) |
| `NVIDIA_KEYS` | comma-separated | fallback (`z-ai/glm-5.3`) |
| `GROQ_KEYS` | comma-separated | small prompts only (`qwen/qwen3.8-27b`; free tier allows about 1k output tokens a minute) |
| `GOOGLE_KEYS`, `HF_KEYS`, `KIOS_KEYS`, `NARA_KEYS`, `VOIDAI_KEYS`, `VYCE_KEYS` | optional | extra fallbacks, one entry per key |
| `TOKENMIX_KEYS` | comma-separated, optional | not needed: Jules now runs on the keyless `opencode/big-pickle`. TokenMix keys stop at 500 requests a day for unpaid accounts |
| `HCN_KEY` | one key | the integration unit's stronger model |

Give each worker a **different** slice of each list. Workers that share a key share its rate limit. The split used here: Mistral 4/4/3, NVIDIA 2/2/2, Groq 5/5/4, TokenMix 2/2/2 across main, A and B. `worker_keys.py` turns the variables into one provider entry per key in `~/.prosper/providers.json` (mode 600).

## Start a worker

1. Open a new Claude Code session on this repository.
2. Make the key variables available to it (see above).
3. Paste the prompt below, with `A` or `B` filled in.

```
You are a Prosper swarm worker "A" (or "B"). Work in artifacts/prosper-backend. Read swarm/README.md first.
1. Run: bash swarm/worker_setup.sh   (installs deps and builds the provider list from the key env vars; prints counts, never keys)
2. Run: bash swarm/ensure.sh A swarm/specs/batch2-a.json   (use B and batch2-b.json for worker B). This starts the server and the runner; builds run 10 at a time.
3. Keep this session busy: wait in a background loop (about 25 minutes at a time) so the container does not idle and reset. Every 30 minutes, run `bash swarm/ensure.sh` alone (it also pulls the main session's fixes and control file) (no arguments; it restarts the server and runner if the container was reset), then report in two lines: passed, failed, in flight from /workspace/swarm/progress.json.
4. Arm a recurring wake with the send_later tool every 30 minutes whose message repeats step 3. It survives container resets; background processes do not.
5. Every hour, and when the runner prints ALL DONE, run: bash swarm/worker_export.sh   (packs the results and pushes them to your branch).
Rules: never print or commit keys; never use pkill -f or pgrep -f (they kill your own shell); do not change the pipeline code. Pipeline fixes happen on the main session, after the baseline is measured.
```

## What the scripts do

- `worker_setup.sh`: creates a venv (`/tmp/pv`), installs `requirements.txt`, installs any module `import main` still misses, writes `.env` (random server secrets), runs `worker_keys.py`.
- `restart_server.sh`: starts uvicorn with the swarm settings (asset generation on, Jules on tokenmix, one repair session per build, LLM usage log at `/workspace/llm_usage.jsonl`).
- `ensure.sh <name> <specs>`: idempotent. Restarts the server if port 8000 is closed, forgets builds that were in flight (a restart kills them) and restarts the runner. Run it alone: running it in the same shell command as a `kill` has left the runner dead.
- `scripts/swarm_run.py`: keeps N builds in flight and records each outcome from the conductor's event log: passed (last play gate verdict is playable), failed (units never approved, or Jules gave up) or stalled. `SWARM_PARALLEL=10` is the default; more than that slows every build on 4 cores.
- `worker_export.sh`: writes `swarm/results/<name>/` (outcomes, run log, gzipped LLM usage, gzipped training records) and pushes it to the current branch. The exporter scrubs env values and token shapes from the records.

## Why sessions need babysitting

An idle Claude Code container is reset: processes die, disk under `/workspace` stays. The runner is written for that (resumable state file; unfinished builds are resubmitted). The 30-minute `send_later` wake brings a reset session back, and a long background wait keeps a live session awake.

## Merging the results (main session)

```
git fetch origin <worker-branch>
git checkout origin/<worker-branch> -- artifacts/prosper-backend/swarm/results/<name>
```

Then `scripts/prelaunch_bench.py report` reads the usage logs for the provider table, and the per-worker `state.json` files give pass rate, Jules rounds and failure reasons by family. Concatenate the `training/*.jsonl.gz` files for the Prosper-2B dataset (see `Docs/PROSPER-2B-DATASET.md`).

## After the workers start

Tell the main session. It then removes the keys given to workers from its own `~/.prosper/providers.json`, so no key is used by two machines.

Rotate every key used here when the run is over: they sat in chat and in environment settings.

## Orchestration over git

Workers cannot be messaged, so the main session steers them through this branch (`claude/prosper-repo-review-hpn2d2`) and reads their state from theirs.

- **Down (main to worker):** `swarm/control/<name>.json`, one file per worker. Fields: `drain` (true: stop starting new builds, let the running ones finish), `export_seq` (raise the number to make the worker pack and push its results now), `note` (a line the worker prints). Pipeline fixes travel the same way: they are commits on this branch.
- **Up (worker to main):** `swarm/results/<name>/` on the worker's own branch: `state.json`, `progress.json`, `run.log`, `llm_usage.jsonl.gz`, `training/`, and `sync.json` (which commit it runs, whether the last sync merged, restarted or hit a conflict).
- **How a worker follows:** `ensure.sh` runs `sync.sh` first. It fetches this branch, merges it (a conflict is aborted and reported, never forced), flags a server restart if `conductor/`, `core/`, `scripts/` or `main.py` changed, applies the control file, and runs an export when `export_seq` changed. The worker's ordinary 30-minute `ensure.sh` tick is all it takes.
- **One manual step per worker, once:** a worker created before this existed has no `sync.sh`. It must run the merge from "Updating a running worker" a single time. From then on it is automatic.
- The merge restarts the worker's server, so builds in flight are lost and resubmitted. A merge that touches no pipeline code restarts nothing.

## Updating a running worker

When the main session pushes a pipeline fix, a worker takes it like this (builds in flight are lost and resubmitted, so do it once, early):

```
git fetch origin claude/prosper-repo-review-hpn2d2 && git merge --no-edit origin/claude/prosper-repo-review-hpn2d2
bash swarm/restart_server.sh
bash swarm/ensure.sh        # run alone, after the restart
```

Fix 790bbf71 (2026-10-05): a unit-level provider override such as the integration unit's hcn model now goes ahead of the user's own providers. Before it, `integration_pass` ran on the first custom provider (Mistral), not on hcn. Builds submitted before this fix are reported as a separate cohort.

Fix (2026-10-05, decomposer): a system that is not a scene no longer declares files under `scenes/`. The decomposer prompt told every client system to list "the scene files it implements", so `projectile_system`, `enemy_spawner`, `deck_management` and others got `src/scenes/<name>.js`, the builder wrote a Phaser Scene for them under an invented key, scene_flow parked the unit and the build ended with "Units never approved". That was 4 of the first 11 swarm builds. The prompt is reworded and a normalisation step moves such files to `systems/<id>/`.

Fix (2026-10-05, strong provider): the builder only applied `PROSPER_STRONG_PROVIDER` when `PROSPER_FIRST_PROVIDER` was also set, and the swarm setup sets only the first. So `integration_pass` never reached hcn on any machine (110 of 110 calls on Mistral). It now applies whenever `PROSPER_STRONG_PROVIDER` is set.

Fix (2026-10-05, Jules): every TokenMix key hit "Daily request limit exceeded: 500 requests per day", so Jules sessions spun without changing a file. Jules now runs on `opencode/big-pickle`, which needs no key. opencode also hung for 100 s on a one-word prompt through Mistral and NVIDIA (both through the openai-compatible provider; cause not found), so those are not used. The repair agent also treats a spent allowance as a quota stop (rotates key, then falls back to the next model) instead of waiting for a stall.
