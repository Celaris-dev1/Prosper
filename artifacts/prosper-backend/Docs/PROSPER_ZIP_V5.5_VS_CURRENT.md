# Prosper: `Prosper-v5.5-Normal.zip` vs the current repo

Date: 2026-10-16. Zip source: `origin/main:Prosper-v5.5-Normal.zip` (1.3 MB, committed 2026-08-30 in the first workspace import, `213333d6`). Current: branch `claude/prosper-repo-review-hpn2d2` (869 commits after that import, last 2026-10-15).

How this was done: I unpacked the zip into a scratch folder (without its `.env`), then compared file lists, line counts, shared-file contents, dependencies and docs against the git-tracked backend. I did not run the zip's code. All numbers are counted, not estimated.

## 1. What the zip is

- Folder name `Prosper-v5.5-normal`, but its own `Prosper.md` is titled **"v5.4 Master Capability Reference"**. So the filename says 5.5 and the docs say 5.4.
- 446 files, 5.1 MB unpacked. Top level: `Prosper.md`, `docker-compose.yml`, `docker-compose.prod.yml`, `nginx.conf`, `.env.example`, and `artifacts/prosper-backend/`.
- Headline of its docs: Roblox monetization scaffolds (six revenue channels), DataStore generator, subscriptions, anti-cheat for five platforms (Roblox, Godot, Phaser, pygame, Unity), Godot command layer, custom 3D models, AI music.
- It is the multi-engine "autonomous game studio" backend, before the Phaser + three.js template, gate and training work.

## 2. Size

| | Zip | Current (git-tracked backend) |
|---|---|---|
| Backend files | 441 | 6,391 |
| Python files | 245 | 614 |
| Python lines | 61,599 | 150,743 |
| TypeScript/TSX (UI) | 108 tsx + 20 ts | 117 tsx + 646 ts |
| JS | 5 | 996 |
| Markdown | 10 | 63 |
| GDScript | 9 | 40 |
| YAML | 6 | 30 |

Python is about 2.4 times larger. The file count jump (6,391) is mostly data: 1,109 skill seed files, 1,177 saved chat files, and about 640 TypeScript and 990 JS files that are template and skill seed code, not application code.

## 3. Shared code: how much changed

- 439 files exist in both. **298 are byte-identical (68%)**. 141 changed, of which 115 are Python.
- Only 2 files exist in the zip and not now: `MCP.md` and `agent/puter-sidecar.js`.
- 5,952 files exist only in the current repo.

The identical files are the stable base: most of `core/`, `routes/`, `memory/`, `addons/`, `agent/`, and docker/nginx config (`docker-compose.yml` and `nginx.conf` have no diff).

## 4. Where the code grew (the build pipeline)

| File | Zip lines | Now |
|---|---|---|
| `conductor/builder.py` | 317 | 5,682 |
| `core/game_system_merger.py` | 296 | 2,894 |
| `conductor/decomposer.py` | 234 | 1,922 |
| `conductor/integrator.py` | 85 | 651 |
| `conductor/queue.py` | 230 | 727 |
| `core/llm.py` | 319 | 777 |
| `core/cost_router.py` | 193 | 586 |
| `routes/search.py` | 253 | 617 |
| `routes/chat.py` | 107 | 453 |
| `mcp_server.py` | 383 | 719 |
| `conductor/gate.py` | 59 | 217 |
| `memory/graph.py` | 48 | 325 |

The conductor (decompose, build, merge, integrate, gate) went from a thin skeleton to the core of the product. The gate (quality checks) grew about 3.7 times. One file shrank: `routes/setup_wizard_web.py` 475 to 176 lines.

## 5. New since the zip

**Modules added to `core/` (about 45):** license and activation (`activation_client`, `activation_server`, `license_gate`, `license_public_key.pem`, `release`, `release_stamp`), payments (`stripe_signature`, `paystack_payments`, `bank_transfer`), data sharing and training export (`data_sharing`, `training_export`), planning (`scene_planner`, `scope_router`, `gdd_analysis_phase`, `gdd_chunking`, `gdd_context`, `search_planner`), build tooling (`esbuild_cmd`, `build_manifest_generator`, `build_quality_test`, `file_count_enforcement`, `constants_injector`, `js_service_generator`, `docker_compose_generator`), asset handling (`asset_router`, `protected_assets`, `replicate_client`), Godot and Roblox helpers (`godot_wirer`, `godot_scenes`, `roblox_assembler`), plus `custom_providers`, `game_conductor_v551`, `db_pool`, `paths` and `setup_*`.

**Routes added (12):** `asset_fetch`, `bank_payments`, `buy_page`, `conductor_unified`, `custom_providers_api`, `data_sharing`, `game_conductor_v2`, `gdd_upload`, `paystack_payments`, `setup_page`, `user_packs` and related. Routes went from 70 to 82 files.

**Whole folders that did not exist in the zip:**
- `tests/`: 0 to 173 files
- `scripts/`: 0 to 70 (including the training-data and benchmark tooling)
- `swarm/`: 0 to 82 (the build swarm and the integration-row generator)
- `scaffolds/` (21) and `packs/` (15): template material
- `kaggle_work/` (4), `contracts/`, `Docs/`, `Report/`

**Skill seeds:** `conductor/skill_seeds/` now holds hundreds of files per template family, for example `phaser__management__small`, `phaser__physics__small`, `threejs__strategy_3d__large`, `threejs__city_builder__large`, `threejs__space_trader__large`, `threejs__dungeon_3d__large`. This is the Phaser and three.js template library. The zip has none of it.

## 6. Dependencies and config

- New Python packages: `beautifulsoup4`, `docker`, `faiss-cpu`, `fastembed`, `networkx`, `numpy`, `psutil`, `pyjwt[crypto]`, `stripe`. Meaning: semantic memory (faiss, fastembed, networkx), licence tokens (pyjwt), payments (stripe), container control (docker).
- `.env.example`: one new key only, `SEARXNG_URL`.
- Docker compose and nginx: identical to the zip.

## 7. Platforms and focus

- The zip documents five targets: Roblox, Godot, Phaser, pygame, Unity.
- The current repo still carries the Godot and Roblox modules (22 platform-named core files now vs 17 then), so nothing was removed.
- The new work is concentrated on **Phaser (2D) and three.js (3D)**: templates, add-ons, gates, benchmarks, and a small self-hosted model trained to pick templates and wire units.
- Roblox monetization/anti-cheat from the zip's headline is unchanged code; it is no longer the product's focus.

## 8. Quality and verification

- Zip: no `tests/` folder in the backend.
- Current: 173 test-tree files, regression scripts, a quality gate that plays the generated game, screenshot baselines, and benchmark runs.
- This is the largest practical difference: the zip could generate games, the current repo can also check them.

## 9. Business and release features

Not in the zip, present now: licence key check and signed activation, paid-pack installer, release builds (three platform zips via CI), payments (Stripe, Paystack, bank transfer), a buy page, opt-in data sharing. The zip has none of this, so it is a free/self-hosted build only.

## 10. Security finding (act on this)

The zip contains `artifacts/prosper-backend/.env` with populated values for `PUTER_AUTH_TOKEN`, `PUTER_API_KEY`, `UPSTASH_REDIS_REST_TOKEN`, `TELEGRAM_BOT_TOKEN` and `PROSPER_SECRET_KEY` (checked by value length only; I did not print or use them). The zip is committed to `origin/main`, so it is in git history. **Rotate those credentials.** Deleting the zip from the branch does not remove it from history.

## 11. Repository hygiene

- The zip lives on `origin/main` but not on this working branch (a later commit stopped tracking it).
- Current backend still tracks a lot of runtime data (saved chats, skill DBs, `auth.db`, `game.db`, `prosper.db`). That should be reviewed before any public release.

## 12. Verdict

- **Same ancestor.** About 68% of shared files are unchanged, so the zip is the foundation, not a different product.
- **Current is a different class of product:** 2.4 times the Python, a rebuilt conductor (5,682-line builder vs 317), tests, gates, licences, payments, and a Phaser/three.js template library.
- **The zip still wins on:** nothing functional. It has two files the repo lacks (`MCP.md`, `puter-sidecar.js`); check whether the sidecar is needed for the Puter integration.
- **Use the zip as:** a historical snapshot and a reference for the multi-engine (Roblox/Unity/pygame) feature set. Do not ship it.

## Not checked

I did not run the zip, compare UI behaviour, or review the 141 changed shared files line by line beyond size and churn. The "only in zip" count of 2 depends on matching file paths exactly.
