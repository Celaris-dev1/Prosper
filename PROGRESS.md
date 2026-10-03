# Prosper: pack, template and licensing plan — progress

> The full roadmap (engines, every template, add-ons, assets, skills, Celaris, launch) is in [PLAN.md](PLAN.md). This file only tracks the current position.

Last updated: 2026-10-03. Branch: `claude/prosper-repo-analysis-hfdtez`. Work lives under `artifacts/prosper-backend/`.

## Where we are right now

**Current step:** building the Phaser idle-tycoon template `phaser.management.small` ("Tiny Tycoon"), item 1 of the "missing Phaser templates" list (#34).

State of that step (uncommitted work-in-progress files are committed together with this note):

- Done: economy module `econ_system/Economy.ts` (pure, tuned: a greedy bot wins the 5M goal in about 24 min), headless sim `tests/js/econ_sim.mjs`, scenes (`Preloader`, `MainMenu`, `Town`, `GameOver`), `ui_system/Ui.ts`, `config.json`, Kenney tiny-town art and CC0 sounds picked with licence records. The seed bundle builds without errors.
- Not done yet: I started a browser screenshot of the town (script `/tmp/claude-0/shotmg.cjs`) but have not looked at the result. Still to do for this template: check the house art composition visually, write `tests/test_phaser_management_logic.py`, add knobs to `pack.json` (`title`, `goal`, `difficulty`, `clickPower`, `accent`, `accent2`), run `python -m conductor.packs migrate`, run `python -m conductor.packs regress phaser.management.small` (play gate), then commit.

Everything else listed under "Done" below is committed and pushed. `python -m conductor.packs validate` reported 41 packs, 0 problems at the last check, and `regress --static` is green.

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
- In progress: `phaser.management.small` (Tiny Tycoon).
- To do:
  - `phaser.narrative_ui.small`: visual novel / quiz with branching choices and stats.
  - `phaser.runner.small`: endless runner (side_view).
  - `phaser.survivors.small`: auto-fire survivors-style arena (top_down_action) with level-up picks.
  - `phaser.breakout.small`: replaces the weak `phaser.arcade.small` (missing assets).
  - Rebuild or retire `phaser.action.small` (weak Pong).
- Art plan: Kenney tiny-dungeon, tiny-town, top-down-shooter, pixel-platformer, ui-pack, game-icons, particle-pack via `conductor/asset_fetcher/kits3d.py`.

### 6. three.js templates with multiplayer (#35)
Shared runtime pack `threejs.runtime` (Game, Assets with instanced `batch`, Audio with sample overrides, Input, Ui, Camera, Collide, Net, Config).
- Done and gate-playable: racing (Neon Circuit), platformer (Sky Hop), dungeon (Crypt Delve, `third_person_3d`), tower defense (Bastion Rush, `strategy_3d`), survival (Wilds Watch, `survival_coop_3d`). Each has a headless logic test and co-op via `?online=1`.
- Existing and working but old style: `threejs.arena_3d.small` (own server-authoritative net client). To do: refactor onto the runtime and Kenney assets, only if it does not break its multiplayer gate.
- To do: medium and large variants through 3D add-on packs (boss, extra waves, power-ups, day-night, etc.).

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
