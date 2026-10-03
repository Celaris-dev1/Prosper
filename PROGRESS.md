# Prosper: pack, template and licensing plan — progress

> The full roadmap (engines, every template, add-ons, assets, skills, Celaris, launch) is in [PLAN.md](PLAN.md). This file only tracks the current position.

Last updated: 2026-10-03. Branch: `claude/prosper-repo-review-hpn2d2`. Work lives under `artifacts/prosper-backend/`.

## Where we are right now

**Current step:** the 3D add-on mechanism is built and proven; next is the generated-asset path (#36, models wired into the asset pipeline with provenance), then more 3D templates and add-ons. The remaining Phaser templates (runner, survivors, breakout, twin-stick) are paused at the user's request to focus on 3D.

Done this stretch:
- `threejs.city_builder.small` ("Hexhaven"): seeded hex island, six buildings, adjacency bonuses, food/housing/starvation, day clock, goal vs day limit; pure `City.js` and `Hex.js`; Kenney hexagon-kit art with licence records; `tests/js/city_sim.mjs` + `tests/test_threejs_city_logic.py` (8 green); knobs; browser-screenshot checked; 3D play gate passes.
- 3D add-on mechanism: `conductor/addons/runtime3d/host.js` (AddonHost + AddonRunner, same contract as the Phaser host), `conductor/addons/strategy_3d/` (CAPS.md + `day_night`, `random_events`, `trade_ships`), `conductor/addons/compose.py` (`python -m conductor.addons compose <small seed> <scale>`), catalog/select/lint/files understand `index.js`, `addon.json` can limit an add-on to `templates`, registry knows `threejs.addon-host` and the add-on packs.
- `threejs.city_builder.medium` (day-night + random events) and `.large` (+ trade ships) composed from the small seed; all three pass the real 3D play gate; the add-ons were also checked live in a browser (installed, running, self-tests pass). The gate caught a real bug on the way (an add-on read the city before it existed), fixed in the glue and in the add-ons, with a regression test.
- `tests/js/addon3d_sim.mjs` + `tests/test_addons3d.py` (11 green). `validate`: 50 packs, 0 problems. 100 tests green across the files I touched.

Not done / open: no Prosper LLM build was run (this VM has no Fireworks/Groq provider keys; only the deterministic seed-to-gate path was exercised), generated assets are not yet in any pack, ACE-Step music never finished, Tiny Tycoon art has no human look and its `difficulty` knob is not wired to the economy.

Python note: the repo needs Python 3.12 or newer (the gate fails to parse on 3.11).

Everything else listed under "Done" below is committed and pushed.

## The task (from the user)

> From the existing phaser templates, if there are some genres or games that we don't have a template for, build it. Then make the three.js templates, same layout from phaser, plus multiplayer and stuff, use Celaris if you need to. Assets addons etc. Start carving out Celaris as skills templates addons assets. Do a proper pack manifest as versions. Polishing packs. Regression tests. Proper three.js assets and audio (download if you need to). Customisation knobs. Licensing engine. Update todos.

Constraints that still apply: launch engines are Phaser (2D) and three.js (3D), Godot is parked ("coming soon"), Roblox later. Target launch before Oct 23. Release builds must turn off the `PROSPER_DEV_MODE` licence bypass. Every failure is fixed in the pipeline, never by hand-fixing a game. Do not start #27 (pre-launch benchmark) or #28 (fine-tune plan) without the user. No `.env` or secrets in git. No PRs unless asked.

## Plan and status

### 1. Pack manifest, versions, loader (#30) — done
`pack.json` per pack (schema 1: id, kind, semver version auto-bumped on content change, engine, family, scale, requires/recommends/provides/needs, license, verified record with content hash, knobs, vendored, failing). Drift = content hash differs from the verified hash. CLI: `python -m conductor.packs list|validate|migrate|licenses|resolve|knobs|regress|history|celaris|export|vendor`.

### 2. Licensing engine (#31) — done
SPDX normalisation, policy check, per-asset coverage from asset manifests and `licenses.json`, unnamed-author block for CC-BY, attribution file, advisory audit in builds. `known_issues.json` is now empty: the one unlicensed tile in `phaser.tower_defense.large` was replaced by a generated CC0 tile.

### 3. Regression tests (#32) — done, ongoing
Static CI (`regress --static`, `tests/test_packs.py`), real play gate (`regress <id>`), history in `data/packs/regression.jsonl`. Each new template adds a headless logic sim under `tests/js/` plus a pytest file. Pipeline bugs found along the way are fixed in `core/game_system_merger.py` with regression tests (three.js promotion on Phaser trees, import fixer, JS three.js boot, guarded auto-start call).

### 4. Carve Celaris into packs (#33) — partly done
Done: secret scrub, manifests for service/module packs from the Celaris repo, relay multiplayer messages (`pose`, `event`) in the Celaris scaffold backend.
To do: boot/smoke tests per service pack (currently only node lint), carve more skills, templates and assets (accounts, market, economy, etc.).

### 5. Missing Phaser templates (#34) — in progress
Phaser families: management, narrative_ui, turn_based, side_view, top_down_action, top_down_adventure, grid_puzzle, physics_toy, wave_defense, racing.
- Done: `phaser.rpg_battle.small` (Dungeon Party, turn_based, play gate passes, sim shows normal about 90%, hard about 18% for a mid-level bot).
- Done: `phaser.management.small` (Tiny Tycoon, play gate passes).
- To do:
  - `phaser.runner.small`: endless runner (side_view).
  - `phaser.survivors.small`: auto-fire survivors-style arena (top_down_action) with level-up picks.
  - `phaser.breakout.small`: replaces the weak `phaser.arcade.small` (missing assets).
  - Rebuild or retire `phaser.action.small` (weak Pong).
- Art plan: Kenney tiny-dungeon, tiny-town, top-down-shooter, pixel-platformer, ui-pack, game-icons, particle-pack via `conductor/asset_fetcher/kits3d.py`.

### 6. three.js templates with multiplayer (#35)
Shared runtime pack `threejs.runtime` (Game, Assets with instanced `batch`, Audio with sample overrides, Input, Ui, Camera, Collide, Net, Config).
- Done and gate-playable: racing (Neon Circuit), platformer (Sky Hop), dungeon (Crypt Delve, `third_person_3d`), tower defense (Bastion Rush, `strategy_3d`), survival (Wilds Watch, `survival_coop_3d`). Each has a headless logic test and co-op via `?online=1`.
- Existing and working but old style: `threejs.arena_3d.small` (own server-authoritative net client). To do: refactor onto the runtime and Kenney assets, only if it does not break its multiplayer gate.
- Done for the city builder: medium and large via 3D add-on packs (`day_night`, `random_events`, `trade_ships`). To do: add-ons for the other 3D templates (boss, extra waves, power-ups, weather) and the other medium/large variants.

### 7. three.js assets and audio (#36) — partly done
Done: `kits3d` fetches Kenney CC0 3D and audio kits with licence records; dungeon, tower defense and survival use real samples; `Game.boot({ models, sounds })` loads them.
To do: sounds for racing and platformer, more 3D kits, music loops.

### 8. Customisation knobs (#37) — partly done
Done: knobs declared in `pack.json` for every new template and validated against `asset_manifest/config.json` (every config key has a knob, defaults match, values legal).
To do: knobs for older templates, add-ons for the new templates.

### 9. Polish pass (#38) — not started
Visual checks, HUD, performance, re-run `regress` after every change, fix failing and old templates (`godot.arena_3d.small` export-failed, parked).

## Known open items

- `godot.arena_3d.small` fails export (parked with Godot).
- `phaser.action.small` and `phaser.arcade.small` are weak and need replacing.
- Celaris service packs have lint only, no boot tests.
- Server and the hourly routine (`trig_01KxfJPbLNnQthfPXcPdYJJW`) are off.
- User actions: rotate Vyce and Gonka keys and any reused Celaris passwords (old values remain in git history); decide on caveman skill pruning.

## How to resume

1. `cd artifacts/prosper-backend`, finish the checklist under "Where we are right now".
2. After any template change: `venv/bin/python -m conductor.skill_seeds.build_seed <seed dir>`, `python -m conductor.packs migrate`, `python -m conductor.packs regress <id>`, `python -m conductor.packs validate`, then the pytest files in `tests/`.
3. Commit with the attribution trailers and push to `claude/prosper-repo-analysis-hfdtez`.
