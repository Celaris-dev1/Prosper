# Prosper: pack, template and licensing plan — progress

> The full roadmap (engines, every template, add-ons, assets, skills, Celaris, launch) is in [PLAN.md](PLAN.md). This file only tracks the current position.

Last updated: 2026-10-03. Branch: `claude/prosper-repo-review-hpn2d2`. Work lives under `artifacts/prosper-backend/`.

## Where we are right now

**Phase 3 (platform and money) result:** licensing now actually enforces. Found and fixed: the licence check never gated the API (only redirected the home page), startup was fail-open, `DEBUG`/`PROSPER_SKIP_LICENSE` bypassed it and the release guard ignored them, a release build still trusted an environment-supplied licence key/secret, activation saved unverified tokens and sent a throwaway machine id, deactivate did not remove the real token, nothing in the repo issued tokens (activation service built), the Stripe webhook accepted unsigned events when its secret was unset, PyJWT was missing from requirements, tier names disagreed between checkout and the store. All covered by tests including a pay -> PIN -> activate -> use -> revoke end-to-end test (131 licence/pack tests). Needs the owner: the two key pairs, the activation server, Stripe, email, a lawyer for the terms, and a real release build.\n\n**Phase 2 (content), so far:** the arena is on the shared runtime (touch controls, sounds, knobs, add-ons `power_ups`, `overdrive`) and its online mode still passes the two-client gate; the space trader Starlane is built (economy proven by a headless trading bot, tuned so a good trader wins in about nine minutes and random trading or idling never wins; played end to end in a real browser: dock, buy, fly around an asteroid field, sell at a profit) with add-ons `market_events` and `bounty_hunter`. Real-play findings fixed: stars and planets were beyond the camera's far plane, nothing stopped the ship flying off into the void, asteroid damage too harsh, no warning for fields. Phase 2 closed. Moved to Phase 5 (together with the planned Phaser add-ons, because a Phaser medium needs the add-on host wired into the seed plus its add-ons): a medium for each new Phaser template. Decided not to build `?online=1` for the tower-defense, city-builder and space-trader templates (single-player strategy/economy games).

**Phase 1 (quality gates) result:** the 3D gate now checks add-ons and a render budget, every 3D template has a screenshot baseline, and the 3D builds were played at 960x540 and at four screen sizes. Real bugs found by playing and fixed: perf overlay showed 0 draw calls at low fps, add-on overlays collided with the game HUD, phone portrait HUD was cut off, text under 11px, fixed FIRE/JUMP/ALT touch buttons in every game, touch pad covering the survival build bar, short phones cut the menu title. Not fixed: the arena template has no touch controls (Phase 2 refactor).

**Latest (this stretch):** full-catalogue play gate re-run: every template is playable except the parked `godot.arena_3d.small` (three Phaser templates failed only when three browsers ran in parallel and pass serially; use `--jobs 1` or 2 for a trusted run). Genre add-ons for racing, platformer and dungeon are wired into the glue, composed into medium/large, gated, and verified live in a browser (installed, self-tests pass).

**Current step:** every 3D template now has medium and large variants; next is a new 3D template or add-ons with real gameplay for the dungeon/survival/racing/platformer templates, then the remaining polish items (screenshot baselines, touch controls) and the Celaris design-knowledge skills. The remaining Phaser templates (runner, survivors, breakout, twin-stick) stay paused at the user's request to focus on 3D.

3D medium/large for every template (plan 3.2): the runtime `Game` now has `hooks` (start, over, update, state) and `addonCaps()`; all 3D templates wire the add-on host with a few identical lines; cross-family add-ons live in `conductor/addons/common_3d/` (`weather`: rain/snow cycles, fog thickens, reduced motion keeps the fog and skips the particles; `perf_overlay`: F3, fps counted from animation frames, whole-frame draw calls and triangles, red over budget, published to the gate state). `compose` derives the add-on family from the seed's genre and records `addon_packs` and `knobs_from` in `SKILL.json`, so `migrate` derives requirements and knobs. Medium = day_night+random_events+weather (city), extra_waves+weather (tower defense), weather (the other four); large adds perf_overlay, trade_ships, airstrike. All 19 3D templates (6 small, 6 medium, 6 large, arena) pass the real gate; the large racing build was checked live (overlay shows real draw calls/triangles, `?reduce=1` reaches the add-on). The overlay's first version counted fixed update steps (always 60 fps): found in the live check, fixed and tested. `validate`: 64 packs, 0 problems; 90 tests green across the touched suites.

Accessibility (plan section 9 gap): `a11y` in the shared 3D runtime (`packs/module/threejs-runtime/src/util.js`): reduced motion (silences the camera shake and UI animation) and large text (enlarges HUD and menus). Precedence: `?reduce=1|0` / `?large=1|0`, then the player's stored choice, then the OS `prefers-reduced-motion`; both are checkboxes in the pause menu. Runtime bumped to v1.0.6, re-vendored into all ten 3D templates and rebuilt; all eleven 3D templates pass the real gate again. `tests/test_runtime_a11y.py`: 4 green.

CI: `.github/workflows/packs.yml`. On every push/PR: no tracked `.env`, `migrate` leaves no diff, `validate`, `regress --static`, add-on lint, release guard, the pack/add-on/asset/signing/installer/docs/skills/knobs/runtime tests and every template logic sim, and generated docs/skills are up to date. Nightly (and on demand): the full real play-gate on every template, failing on any non-playable pack except the three known ones. Not run here (no GitHub runner), the YAML parses and every command in it was run locally.

Skills: `python -m conductor.packs skills` writes `skills/prosper-<family>/SKILL.md` (16 families: templates, start-from, knob union, add-ons, how the play gate judges it and how it fails) and `skills/celaris-<pack>/SKILL.md` (9 service packs: ports, env, databases, parsed HTTP routes); `tests/test_pack_skills.py` (5 green). Regenerate after pack changes.

Docs: `python -m conductor.packs docs` writes a README per template and an index to `Docs/templates/` from the manifests (how to play from the game's own help, knob table with ranges, add-ons included or addable, credits, licences, verification), `tests/test_pack_docs.py` (4 green). Regenerate after any pack change.

Installer: `python -m conductor.packs install DIR` (`conductor/packs/install.py`, `tests/test_pack_install.py`, 11 green) checks manifest and hash, the user's tier, the signature (required for paid packs, and any present signature must verify), the licence policy and dependencies before an atomic copy; no downgrades.

Test-suite health (full suite, base branch vs this branch): base 54 failed / 425 passed, this branch 55 failed / 515 passed; all failures are in the older `test_cc*` files and identical except `tests/test_cc1.py::test_t18_schema_validation`, which is flaky by design (it draws random genres and fails when it draws `rts`). One pre-existing test writes assets/verification files into `data/skills/templates/phaser__shooter__medium` when the suite runs; clean it with `git clean` before committing.

Platform (plan 1.8-1.9, section 10), see `Docs/licensing-and-store.md`:
- Pack signing (`conductor/packs/signing.py`): Ed25519 over id, version, kind, engine, content hash, licence, requirements and store terms; fails closed (unsigned, no key, wrong key, changed files/version/licence/price); CLI `keygen | sign | verify`; `validate` reports a stale signature. No private key in the repo; the public key ships as `conductor/packs/pack_signing_public.pem` (not yet created: the owner generates the pair).
- Store (`conductor/packs/store.py`): `store` block (price, tier free/pro/studio, sku), `entitled(manifest, user_tier)`, a signed index (`python -m conductor.packs index`) that skips failing packs.
- Release mode (`core/release.py`, `scripts/make_release.py`, `main.py`): a release build ignores `PROSPER_DEV_MODE`; `make_release.py` refuses when the bypass is configured anywhere and writes `RELEASE`; `/health` reports `release`.
- `tests/test_pack_signing.py` and `tests/test_release_mode.py`: 18 green.
- Found and fixed on the way: seed installed-copies only refresh when `seed_version` is bumped, and the seven knob seeds had not been, so deployed copies would have stayed stale. Bumped; installed copies refreshed; `validate` clean (54 packs, 0 problems).
- Not built: checkout/payment, the download server, a client installer that calls `entitled` and `verify`, the hosted tier.

Done in this stretch: real CC0 sound samples for `threejs.racing_3d.small` and `threejs.platformer_3d.small` (licence-covered, both pass the gate); 3D add-ons for Bastion Rush (`extra_waves`: five harder waves with a boss every third; `airstrike`: B key, 40 s cooldown), composed into `threejs.strategy_3d.medium` / `.large`, all three pass the 3D gate, and the large build was checked live in a browser (add-ons installed, HUD shows WAVE 0/15, B killed 6 enemies and started the cooldown, self-tests pass). `tests/test_addons3d.py`: 13 green.

Catalogue gate (every template, real play gate): 24 playable, 4 not. Known failing: `godot.arena_3d.small` (no Godot binary here, parked), `phaser.action.small` (blank render, weak Pong) and `phaser.arcade.small` (missing assets), both now retired and replaced by `phaser.twinstick.small` and `phaser.breakout.small`; the four new Phaser templates (runner, survivors, breakout, twinstick) all pass the real gate, so the remaining non-playable template is `godot.arena_3d.small`. `phaser.adventure.small` failed the gate for a real reason (the idle player was killed in 5 s by enemies converging at spawn); fixed with a 2 s spawn grace and 900 ms hit invulnerability, and the same pass found that my own `maxHealth` knob never reached the player controller (now wired). It passes again.

Knobs: `conductor/skill_seeds/add_knobs.py` (tested by `tests/test_add_knobs.py`, 9 green) gave shooter, racing, adventure, physics, card game, tower defense and puzzle a `config.json`, preloader/glue/menu wiring and pack knobs; all seven pass the gate with knobs. Not yet: platformer small/medium, `threejs.arena_3d.small`, and add-ons.

Celaris smoke tests: `python -m conductor.packs smoke` (docs: `Docs/service-smoke-tests.md`, tests: `tests/test_pack_smoke.py`, 7 green) booted all 40 services of the 9 service packs against a throwaway environment with unreachable databases: every one binds its declared port, answers HTTP and stays up (results recorded on the packs in the Celaris repo, branch `claude/prosper-repo-review-hpn2d2`). Limits: most services answer 404 on `/health` (no health route), so this proves start-up and routing only; behaviour that needs Postgres/Mongo/Redis is untested because those servers are not running here.

Done since the last note:
- `conductor/asset_gen/` (see `Docs/asset-generation.md`): backend registry with licence policy (only models whose licence passes may run: sdxs-512 OpenRAIL++, tiny-sd OpenRAIL-M, TripoSR MIT; sd-turbo refused with the reason), provenance records in the pack's `licenses.json` (model, repo, revision, prompt, seed, params, file hashes) that the licensing engine covers, `generate_image/sprite/mesh`, a CLI (`python -m conductor.asset_gen list|sprite|mesh|audit|verify`), vendored MIT TripoSR code with CPU substitutions, and an opt-in last tier in the asset router (`PROSPER_ASSET_GEN=1`, tier 4, never raises). `licenses.py` knows OpenRAIL and `LicenseRef-Generated`.
- Measured on this 4-core CPU VM: image 2-3 s (sdxs), mesh 20-35 s (TripoSR), portraits with transparent background in 2-7 s. Portraits are good and are now used in `phaser.narrative_ui.small` (4 generated PNGs with records; licence scan: 22 files, 0 uncovered; play gate passes). 3D meshes (tree, barrel) are recognisable, coloured and upright but lumpy: fine as background props only.
- `tests/test_asset_gen.py`: 9 green plus a real-model test (`PROSPER_RUN_MODELS=1`, 10/10 passed in 41 s). 94 tests green across the files I touched; `validate`: 50 packs, 0 problems.

Not done: no Prosper LLM build was run (this VM has no Fireworks/Groq provider keys, so only the deterministic seed-to-gate path and the router tier were exercised); no generated 3D mesh is in a template yet; audio generation (ACE-Step did not finish; Stability audio models are gated and the Hugging Face account used was locked, so they were not pursued); Tiny Tycoon art has no human look and its `difficulty` knob is not wired to the economy.

Python note: the repo needs Python 3.12 or newer (the gate fails to parse on 3.11).

Everything else listed under "Done" below is committed and pushed.

## The task (from the user)

> From the existing phaser templates, if there are some genres or games that we don't have a template for, build it. Then make the three.js templates, same layout from phaser, plus multiplayer and stuff, use Celaris if you need to. Assets addons etc. Start carving out Celaris as skills templates addons assets. Do a proper pack manifest as versions. Polishing packs. Regression tests. Proper three.js assets and audio (download if you need to). Customisation knobs. Licensing engine. Update todos.

Constraints that still apply: launch engines are Phaser (2D) and three.js (3D), Godot is parked ("coming soon"), Roblox later. Target launch before Oct 23. Release builds must turn off the `PROSPER_DEV_MODE` licence bypass. Every failure is fixed in the pipeline, never by hand-fixing a game. #27 (pre-launch benchmark) is done; do not start #28 (fine-tune plan) without the user. No `.env` or secrets in git. No PRs unless asked.

## Plan and status

### 1. Pack manifest, versions, loader (#30) — done
`pack.json` per pack (schema 1: id, kind, semver version auto-bumped on content change, engine, family, scale, requires/recommends/provides/needs, license, verified record with content hash, knobs, vendored, failing). Drift = content hash differs from the verified hash. CLI: `python -m conductor.packs list|validate|migrate|licenses|resolve|knobs|regress|history|celaris|export|vendor`.

### 2. Licensing engine (#31) — done
SPDX normalisation, policy check, per-asset coverage from asset manifests and `licenses.json`, unnamed-author block for CC-BY, attribution file, advisory audit in builds. `known_issues.json` is now empty: the one unlicensed tile in `phaser.tower_defense.large` was replaced by a generated CC0 tile.

### 3. Regression tests (#32) — done, ongoing
Static CI (`regress --static`, `tests/test_packs.py`), real play gate (`regress <id>`), history in `data/packs/regression.jsonl`. Each new template adds a headless logic sim under `tests/js/` plus a pytest file. Pipeline bugs found along the way are fixed in `core/game_system_merger.py` with regression tests (three.js promotion on Phaser trees, import fixer, JS three.js boot, guarded auto-start call).

### 4. Carve Celaris into packs (#33) — partly done
Done: secret scrub, manifests for service/module packs from the Celaris repo, relay multiplayer messages (`pose`, `event`) in the Celaris scaffold backend.
Done: boot/smoke test per service pack (all 40 services boot). To do: carve more skills, templates and assets (accounts, market, economy, etc.); database-backed tests.

### 5. Missing Phaser templates (#34) — in progress
Phaser families: management, narrative_ui, turn_based, side_view, top_down_action, top_down_adventure, grid_puzzle, physics_toy, wave_defense, racing.
- Done: `phaser.rpg_battle.small` (Dungeon Party, turn_based, play gate passes, sim shows normal about 90%, hard about 18% for a mid-level bot).
- Done: `phaser.management.small` (Tiny Tycoon, play gate passes).
- To do:
  - `phaser.runner.small` **[done]**: Dash Runner, a finish-line auto-runner (side_view); pure `Runner.ts` plus a headless sim (perfect bot wins all difficulties with no lives lost, idle/mashing/late play does not).
  - `phaser.survivors.small` **[done]**: Last Light, an auto-fire survivor arena with XP gems and level-up picks (top_down_action); headless sim: kiting bot wins most runs, standing still loses, hard is harder, level-up pauses the clock.
  - `phaser.breakout.small` **[done]**: Brick Break (top_down_action); `phaser.arcade.small` is retired.
  - `phaser.action.small` retired; `phaser.twinstick.small` **[done]**: Neon Siege, a twin-stick wave shooter with dash, shooters, dashers, a boss and drops; headless sim with an aiming/kiting/dashing bot.
- Art plan: Kenney tiny-dungeon, tiny-town, top-down-shooter, pixel-platformer, ui-pack, game-icons, particle-pack via `conductor/asset_fetcher/kits3d.py`.

### 6. three.js templates with multiplayer (#35)
Shared runtime pack `threejs.runtime` (Game, Assets with instanced `batch`, Audio with sample overrides, Input, Ui, Camera, Collide, Net, Config).
- Done and gate-playable: racing (Neon Circuit), platformer (Sky Hop), dungeon (Crypt Delve, `third_person_3d`), tower defense (Bastion Rush, `strategy_3d`), survival (Wilds Watch, `survival_coop_3d`). Each has a headless logic test and co-op via `?online=1`.
- Existing and working but old style: `threejs.arena_3d.small` (own server-authoritative net client). To do: refactor onto the runtime and Kenney assets, only if it does not break its multiplayer gate.
- Done for the city builder: medium and large via 3D add-on packs (`day_night`, `random_events`, `trade_ships`). To do: add-ons for the other 3D templates (boss, extra waves, power-ups, weather) and the other medium/large variants.

### 7. three.js assets and audio (#36) — partly done
Done: `kits3d` fetches Kenney CC0 3D and audio kits with licence records; dungeon, tower defense and survival use real samples; `Game.boot({ models, sounds })` loads them.
To do: sounds for racing and platformer, more 3D kits, music loops. Generated: portraits (done), props via TripoSR (works, rough), audio (not done).

### 8. Customisation knobs (#37) — partly done
Done: knobs declared in `pack.json` for every new template and validated against `asset_manifest/config.json` (every config key has a knob, defaults match, values legal).
To do: knobs for older templates, add-ons for the new templates.

### 9. Polish pass (#38) — not started
Visual checks, HUD, performance, re-run `regress` after every change, fix failing and old templates (`godot.arena_3d.small` export-failed, parked).

## Known open items

- `godot.arena_3d.small` fails export (parked with Godot).
- `phaser.action.small` and `phaser.arcade.small` have been retired (replaced by twinstick and breakout).
- Celaris service packs: boot/smoke tests done; no database-backed behavioural tests yet.
- Server and the hourly routine (`trig_01KxfJPbLNnQthfPXcPdYJJW`) are off.
- User actions: rotate Vyce and Gonka keys and any reused Celaris passwords (old values remain in git history); decide on caveman skill pruning.

## How to resume

1. `cd artifacts/prosper-backend`, finish the checklist under "Where we are right now".
2. After any template change: `venv/bin/python -m conductor.skill_seeds.build_seed <seed dir>`, `python -m conductor.packs migrate`, `python -m conductor.packs regress <id>`, `python -m conductor.packs validate`, then the pytest files in `tests/`.
3. Commit with the attribution trailers and push to `claude/prosper-repo-analysis-hfdtez`.

## Phase 4: launch prep (closed)
- `validate`: 83 packs, 0 problems. Serial `regress`: 44 playable, 1 parked (`godot.arena_3d.small`, no Godot binary here).
- Full pytest: 54 failed, 664 passed, 10 skipped. All failures sit in older files (`test_cc*`, `test_memory_flywheel`, `test_regression`, `test_l3_integration`, `test_godot_wirer_scenes`, `test_curated_kits` (stale: a phaser shooter kit was added later)). `test_packs::test_real_packs_have_no_new_problems` fails only in the full run (order-dependent, passes alone).
- Human-playtest kit: `scripts/playtest_kit.py` (`sheets` writes `Docs/playtest/`, 41 sheets; `aggregate` ranks feedback CSVs).
- `Docs/LAUNCH-CHECKLIST.md`. Secret scan found real provider keys committed in `litellm_config*.yaml` (owner must revoke and rotate; they are in history).
- Next: Phase 5 (next tier), then Phase 6 (real LLM end-to-end pipeline runs, fix pipeline bugs).

## Phase 5: next tier (closed, one sub-task deferred)
- **5a/5b Phaser add-ons and mediums.** `common_phaser` family (leaderboard, achievements, daily_challenge, accessibility) wired into runner, survivors, breakout and twinstick through `addons_glue.ts`; `compose` now builds Phaser mediums; four mediums gated (self-tests pass). 11 tests.
- **5c Kits.** Whole Kenney kits fetched and catalogued (nature, castle, hexagon, roads, space-station, UI, icons, particles, impact/digital audio, jingles, fonts); 2D texture kits and fonts are now pickable with licence records; `Docs/asset-kits.md`. Music loops are still a gap (only jingles are CC0 and reachable).
- **5d Polish.** Platformer small and medium got knobs (run speed is deliberately not one: above 300 the levels' reach check fails). Phaser screenshot baselines (24 packs, threshold 8). `scripts/polish-2d.cjs` measures contrast, text size, cut-off text and real touch targets. Pipeline-wide fixes injected by the merger and applied to all 20 Phaser seeds: rotate hint for landscape games on upright phones, touch-target widener (44 px, only into free space). Open: small HUD text (7 to 10 px) and tightly stacked list rows (33 to 39 px) are template layout work.
- **5e Celaris service templates / 3D asset packs / design skills: deferred.** The scaffold already has accounts, wallet, market, leaderboards, guilds, chat, rooms; packaging them as requestable service templates and a Celaris-backed leaderboard option were not built.
- Own mistakes caught on the way: a cleanup loop deleted new files inside tracked installed copies (fixed, with a test that no page names a missing script); one `phaser.puzzle.small` game-error under load (passes alone, slowest gate at about 92 s).
- Phase 6 is blocked on LLM access: this session has no provider key. The pipeline reads `FIREWORKS_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` or `ANTHROPIC_API_KEY` from the environment.

## Phase 6 and pre-launch benchmark (closed, 2026-10-04)
- Ten real builds through the pipeline: 5 Phaser (all playable, 4 needed Jules) and 5 three.js (4 playable after 2 to 9 repair rounds, Arena 3D not playable). Details: `Docs/BENCHMARK-prelaunch.md`; table in `Docs/playable-games/README.md`.
- Reliability: Phaser 2D about 85%, three.js 3D about 55% (experimental), blended about 80%. Beta scope: Phaser 2D launch, 3D as an experimental extra.
- Ten pipeline bugs fixed along the way (merger double boot, demo-main re-export, DOM id stubs, no unit-demo fallback, syntax errors reported, favicon, Kenney kit tier, mesh backdrop, HUD page colour and prompt, custom providers).
- Prosper-2B dataset exporter: `scripts/export_training_set.py` (first export 167 records, about 0.6 M tokens; provider terms to check before training).
- Open for the owner: rotate pasted keys (Paystack live, Gmail app password, InstaVM, hcn, seekai, siliconflow, xkiro, Mistral, the NVIDIA and bynara keys in the tracked `litellm_config*.yaml`, the licence private key), the committed `.env` and `.env3` on `main`, the `.env` inside Prosper-v5.5-Normal.zip; remove `litellm_config*.yaml` from git; launch-video content never supplied; delete the private setup artifact only if the owner says so.
