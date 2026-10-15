# Prosper: the full plan

Prosper is a self-hosted, multi-engine AI game maker (bring your own LLM keys). A user describes a game; the pipeline picks a template, adds add-ons and assets, builds, and only ships what passes a play gate.

This file is the whole roadmap: engines, template catalogue, add-ons, assets, skills, Celaris carve-out, services, quality, licensing, business and launch. `PROGRESS.md` says where we are inside it right now.

Legend: **[done]** committed and gate-verified, **[wip]** in progress, **[next]** planned for the launch window, **[later]** after launch, **[gap]** needed but not previously written down.

---

## 0. Goals and rules

- Launch scope (before Oct 23): **Phaser (2D)** and **three.js (3D)**. Godot is "coming soon" (parked), Roblox later.
- Every failure is fixed in the pipeline (merger, gate, template, pack), never by hand-fixing one game.
- Everything shipped is a **pack** with a manifest, a version, a licence record and a gate result.
- Release builds turn off the `PROSPER_DEV_MODE` licence bypass.
- No secrets in git. Old Vyce/Gonka keys and reused Celaris passwords must be rotated by the owner.
- Phase 6 and the pre-launch benchmark (#27) are done: `Docs/BENCHMARK-prelaunch.md`. #28 fine-tune plan is not started; the Prosper-2B export (`scripts/export_training_set.py`, `Docs/PROSPER-2B-DATASET.md`) is the data side of it.

---

## 1. Platform foundations

| # | Item | Status |
|---|------|--------|
| 1.1 | Pack manifest (`pack.json` schema 1), semver auto-bump on content change, content hash, drift detection | **[done]** |
| 1.2 | Dependency resolver (`requires`, `recommends`, `provides`, `needs`, version ranges, cycles) | **[done]** |
| 1.3 | Licensing engine (SPDX, policy, per-asset coverage, attribution file, build audit) | **[done]** |
| 1.4 | Regression: static CI + real play gate + history log | **[done]** |
| 1.5 | Knob schema in manifests, validated against each template's `config.json` | **[done]** for new templates, **[next]** for the 20-ish older packs |
| 1.6 | Vendored runtime with hash check (three.js runtime copied into each 3D template) | **[done]** |
| 1.7 | Pack export/import (`export`, source packs via `PROSPER_PACK_SOURCES`) | **[done]** |
| 1.8 | Pack signing + licence-key check for paid packs | **[done]**: signing, entitlements, release mode, licence gate (default deny), activation service, installer takes its tier from the licence; owner steps in `Docs/OWNER-LICENSING.md` |
| 1.9 | Pack store/index file (what is installable, price, version) | **[done]**: signed index with a git-based changelog; checkout is the existing Stripe flow, now fail-closed and tested (needs the owner's Stripe account) |
| 1.10 | Pack upgrade path for a user's existing game (apply new template version, keep their config) | **[gap]** **[later]** |
| 1.11 | Pipeline fixes found by regression (merger promotion, import fixer, JS three.js boot, guarded auto-start) | **[done]**, ongoing |

---

## 2. Engines

### 2.1 Phaser (2D)
Families the pipeline understands: `side_view`, `top_down_action`, `top_down_adventure`, `grid_puzzle`, `physics_toy`, `turn_based`, `wave_defense`, `management`, `racing`, `narrative_ui`.

### 2.2 three.js (3D)
Families: `arena_3d`, `third_person_3d`, `racing_3d`, `platformer_3d`, `survival_coop_3d`, `strategy_3d`. All built on the shared `threejs.runtime` module (Game shell, Assets incl. instancing, Audio with sample overrides, Input, Ui, Camera rigs, Collide, Net, Config).

### 2.3 Godot **[later]**
`godot.arena_3d.small` exists but fails export; parked. Revisit after launch (fix the export, the gate leniency, then 3 more templates).

### 2.4 Roblox **[later]**
`roblox.arena_3d.small` seed exists; needs a gate and a publishing story.

---

## 3. Template catalogue

Scales: **small** (single-screen loop), **medium** (small + 2-3 add-ons baked in), **large** (full game with meta-progression). Medium/large are built by composing add-ons onto the small template, then re-gating.

### 3.1 Phaser templates

| Family | Template id | Game | Status |
|--------|-------------|------|--------|
| grid_puzzle | `phaser.puzzle.small` | Gem Cascade (match-3) | **[done]** |
| side_view | `phaser.platformer.small/.medium` | Kenney platformer | **[done]** |
| top_down_action | `phaser.shooter.small/.medium` | Space shooter | **[done]** |
| top_down_adventure | `phaser.adventure.small` | Zelda-like rooms | **[done]** |
| physics_toy | `phaser.physics.small` | Slingshot | **[done]** |
| turn_based | `phaser.card_game.small/.medium` | Card battler | **[done]** |
| turn_based | `phaser.rpg_battle.small` | Dungeon Party (JRPG battles) | **[done]** |
| wave_defense | `phaser.tower_defense.small/.large` | Bastion tower defense | **[done]** |
| racing | `phaser.racing.small` | Top-down racer | **[done]** |
| management | `phaser.management.small` | Tiny Tycoon (idle tycoon) | **[done]** |
| narrative_ui | `phaser.narrative_ui.small` | Lighthouse Night (branching detective story with stats) | **[done]** |
| side_view | `phaser.runner.small` | Auto-runner with a finish line (jump/double jump/slide/coins/shield) | **[done]** |
| top_down_action | `phaser.survivors.small` | Auto-fire survivors arena, XP level-ups | **[done]** |
| top_down_action | `phaser.breakout.small` | Breakout/arkanoid (replaced the failing `arcade`) | **[done]** |
| top_down_action | `phaser.twinstick.small` | Twin-stick shooter (replaced the weak, blank-rendering `action`) | **[done]** |
| grid_puzzle | `phaser.sokoban.small`, `phaser.falling_blocks.small` | Second and third puzzle loops | **[later]** |
| top_down_adventure | `phaser.roguelite.small` | Procedural room roguelite | **[later]** |
| management | `phaser.farm.small` | Farming sim | **[later]** |
| turn_based | `phaser.tactics.small` | Grid tactics | **[later]** |
| racing | `phaser.driver.small` | Endless traffic driver | **[later]** |
| multiplayer 2D | `phaser.coop_arena.small` | Two-player arena on the Celaris relay | **[gap]** **[later]** |
| (medium/large) | one medium for each new small (runner, survivors, breakout, twinstick) needs the add-on host wired into those seeds plus their add-ons (section 4.2): done together in Phase 5. A large for 3-4 best sellers | **[next]** (with 4.2) / **[later]** |
| cleanup | `phaser.arcade.small` and `phaser.action.small` retired (replaced by breakout and twinstick) | **[done]** |

### 3.2 three.js templates

| Family | Template id | Game | Status |
|--------|-------------|------|--------|
| racing_3d | `threejs.racing_3d.small` | Neon Circuit (3 tracks, AI, co-op ghosts) | **[done]** |
| platformer_3d | `threejs.platformer_3d.small` | Sky Hop (3 solvable levels) | **[done]** |
| third_person_3d | `threejs.third_person_3d.small` | Crypt Delve (procedural dungeon, melee, boss) | **[done]** |
| strategy_3d | `threejs.strategy_3d.small` | Bastion Rush (3D tower defense, 3 maps) | **[done]** |
| survival_coop_3d | `threejs.survival_coop_3d.small` | Wilds Watch (gather, build, zombie nights) | **[done]** |
| arena_3d | `threejs.arena_3d.small/.medium/.large` | Ion Arena on the shared runtime (touch controls, sounds, knobs, add-ons `power_ups`, `overdrive`; online mode kept and re-verified by the two-client gate) | **[done]** |
| strategy_3d | `threejs.city_builder.small` (Hexhaven, hex city builder) | **[done]** |
| third_person_3d | `threejs.space_trader.small/.medium/.large` Starlane: fly a freighter between four stations, trade five goods on a drifting market, fuel/hull/hold, pirates; add-ons `market_events`, `bounty_hunter` (Kenney CC0 ships, stations, asteroids; economy proven by a headless trading bot; played end to end in a browser) | **[done]** |
| arena_3d | `threejs.fps_range.small` (first-person shooter) | **[later]** |
| racing_3d | `threejs.kart.small` (items, drifting) | **[later]** |
| platformer_3d | `threejs.obby.small` (parkour course, checkpoints) | **[later]** |
| survival_coop_3d | `threejs.sandbox_build.small` (voxel-style building) | **[later]** |
| medium/large | `threejs.city_builder.medium/.large` | **[done]** |
| medium/large | `threejs.{platformer_3d,racing_3d,third_person_3d,survival_coop_3d}.medium/.large` (weather; large adds the performance overlay) | **[done]**; genre add-ons: racing (`ghost_lap`, `item_boxes`), platformer (`double_jump`, `speedrun_timer`), dungeon/third-person (`combo_counter`, `floor_modifiers`) **[done]**; survival_coop (`supply_drops`, `blood_moon`) **[done]**; arena **[next]** |
| multiplayer | `?online=1` ghosts + mirrored events on the Celaris relay for racing, platformer, dungeon and survival; server-authoritative rooms for the arena (two-client gate passes). Not planned for the tower-defense, city-builder and space-trader templates (single-player strategy/economy games; a shared-board mode would be a new design) | **[done]** where it fits |
| gap | server-authoritative rooms for competitive games (arena template has it; extend to kart/FPS) | **[gap]** **[later]** |

---

## 4. Add-on packs

Add-ons attach to a template family and change the game without rewriting it.

### 4.1 Existing (Phaser) **[done]**
`physics_toy`: boss, extra_levels, special_shots, tnt_bonus. `top_down_action`: bombs_shield, boss, extra_waves, weapon_upgrades. `turn_based`: boss, extra_fights, map, relics. `wave_defense`: boss, extra_waves, new_tower, tower_upgrades.

### 4.2 Phaser add-ons **[partly done]**
- **[done]** Shared `common_phaser` family for the new Phaser seeds (runner, survivors, breakout, twinstick; wired through `addons_glue.ts`): `leaderboard` (local top ten), `achievements`, `daily_challenge` (UTC-day seed the game reads through `runSeed()`), `accessibility` (reduced motion, high contrast, mute). Mediums are the small seed plus these, built by `python -m conductor.addons compose` and gated. **[next]** a Celaris-backed leaderboard option, cosmetic skins, a colour-blind palette.
- **[next]** Genre add-ons below.
- For the new templates: management (events, prestige tiers, staff), rpg_battle (new heroes, status effects, shop), narrative_ui (relationship meter, endings), runner (power-ups, bosses), survivors (weapons, passives, boss waves), breakout (power-ups, boss).
- Cross-family: daily challenge, leaderboard hook (Celaris `leaderboards`), achievements, cosmetic skins, difficulty modes, accessibility pack (colour-blind palette, reduced motion).

### 4.3 Planned three.js add-ons **[next]**
Boss fight, extra waves/floors, power-ups, weather and day-night, vehicle upgrades, new maps, new tower types, crafting recipes, quest givers, minimap, photo mode, co-op revive, spectator cam.

The 3D add-on mechanism (host, manifest `needs`, compose into the template, gate) is **[done]**: `conductor/addons/runtime3d`, `conductor/addons/strategy_3d` (`day_night`, `random_events`, `trade_ships`), `python -m conductor.addons compose`. 3D add-ons now exist for the city builder (`day_night`, `random_events`, `trade_ships`) and the tower defense (`extra_waves`, `airstrike`); the dungeon, survival, racing, platformer and arena templates have none yet **[next]**.

---

## 5. Asset packs

All third-party assets must be CC0 or an explicitly allowed licence, with a `licenses.json` record per pick (`kits3d pick`).

### 5.1 Done
- 3D (Kenney): space-kit, racing-kit, car-kit, platformer-kit, mini-characters, mini-dungeon, mini-arena, tower-defense-kit, survival-kit.
- Audio (Kenney): impact-sounds, rpg-audio, interface-sounds, digital-audio, music-jingles, sci-fi-sounds.
- 2D (Kenney): tiny-dungeon, tiny-town, match-3, tower-defense top-down, platformer and shooter packs.

### 5.2 Planned **[next]**
- 3D: nature-kit (terrain and cliffs), castle-kit, hexagon-kit (city builder), city-kit-roads, space-station-kit.
- 2D: ui-pack, game-icons, particle-pack, pixel-platformer, top-down-shooter (already in `kits3d`, not yet used).
- Audio: music loops per mood (menu, action, calm, night); ambience (wind, crowd); UI sound set for every template.
- **[gap]** A real music source: Kenney jingles are short. Need CC0 loops (OpenGameArt/FreePD with licence proof) or generated loops.
- **[gap]** Fonts pack (OFL) and a shared icon set so templates look consistent.
- **[done]** Character portraits for the visual novel: generated locally (`conductor/asset_gen`, sdxs-512, OpenRAIL++ output unencumbered, provenance recorded).
- **[done]** Local asset generation under the licence policy (sprites, portraits, rough 3D props); audio generation is **[gap]**.

### 5.3 Rules
Licence record required for every file; unnamed-author CC-BY is blocked; attribution file generated per build; paid asset packs ship under a commercial licence record.

---

## 6. Skills

Skills are reusable build knowledge the agents load (how to build a genre, how to wire a gate).

- **[done]** Pipeline skills inside templates (`SKILL.json` per seed).
- **[done]** One skill per family: how the loop works, which pack to start from, which knobs matter, how the play gate judges it and how it fails. Generated from the catalogue (`python -m conductor.packs skills`, output in `skills/`).
- **[done]** One skill per Celaris service pack (identity, inventory, market-economy, nations, platform, progression, social, combat, world), with ports, environment, databases and the HTTP routes parsed from the source. Skills for the remaining carve (galaxy-specific design knowledge, warfare rules) are **[next]**.
- **[later]** Sold skill packs (see section 10).

---

## 7. Celaris carve-out

Celaris is the author's own 3D space MMO (services + three.js client). It becomes a quarry of packs.

| Pack group | Source | Status |
|------------|--------|--------|
| Secret scrub, credentials helper, no-secrets check | `services/_shared`, `scripts/` | **[done]** (old values stay in history: rotate) |
| Pack manifests for core, identity, inventory, combat, market-economy, nations, platform, progression, social, client-api, three-city, three-planet, three-render, three-ships | `packs/*` | **[done]** (lint only) |
| Relay multiplayer (`pose`, `event`) in the scaffold backend | `scaffolds/celaris` | **[done]** |
| Boot/smoke test per service pack (start, bind, answer HTTP, stay up) | all service packs | **[done]** (database-backed tests **[next]**) |
| Service templates a game can request: accounts, leaderboard, economy, market, guilds, chat, mail, quests, inventory | `services/*` | **[next]** |
| 3D asset and module packs: ships, planets, city, render helpers | `three-*` | **[next]** |
| Full-game template: a small playable slice of Celaris ("space trader") | all | **[next]** |
| Mapping of which service needs which DB tables and ports (`service{paths,ports,env,db}`) | manifests | **[done]** in schema, **[next]** to fill and test |
| Remaining services (galaxy, genesis, metropolis, mining, production, salvage, warfare, mech, npc, ai, security, analytics, events, notifications, onboarding, journal, contacts, contracts, collision, movement, structure, loot, logging, cache, gateway, admin, skill, action) | `services/*` | **[later]** carve as templates need them |

---

## 8. Customisation knobs

Every template exposes a small set of safe knobs (title, difficulty, length, seed, colours, character, map). They are declared in `pack.json`, defaults match `config.json`, and the agent edits config rather than code.

- **[done]** Racing, platformer, dungeon, tower defense, survival, RPG battle.
- **[done]** Tycoon.
- **[next]** All older Phaser templates and add-ons; a knob panel in the UI that reads manifests; presets ("easy", "party", "hardcore").
- **[gap]** Knob changes must re-run the gate (cheap check) before a build is accepted.

---

## 9. Quality, regression and polish

- **[done]** Per-template headless simulation tests with a bot (idle must lose, sensible play wins, hard is harder).
- **[done]** Play gates: Phaser browser gate with family probes; three.js state-based gate (`web3d_play`); multiplayer gate for the arena.
- **[done]** `.github/workflows/packs.yml`: static + tests on every push, full-catalogue `regress` nightly, fails on any non-playable pack except the tracked known ones.
- **[partly done]** Polish pass: 3D done at four screen sizes with touch emulation (`scripts/polish-3d.cjs`, `tests/test_polish_3d.py`): HUD fits and never overlaps, text at least 11px, per-game touch buttons, menu fits a short landscape phone. **[next]** the Phaser templates, audio levels, low-end frame time. Original item: visual check at three viewport sizes, touch controls, HUD readability, audio levels, loading time, frame time on a low-end machine.
- **[partly done]** Failing and weak packs: `phaser.action.small` and `phaser.arcade.small` are retired; `godot.arena_3d.small` stays parked (no Godot binary here).
- **[done]** Screenshot baseline per 3D template (`conductor/packs/baselines`, `python -m conductor.packs baseline`); Phaser templates **[done]** too (`scripts/phaser-look.cjs`, threshold 8 because 2D frames are calmer; a near-identical pair such as survivors and twinstick is not told apart by a 16x9 grid, a blank or broken picture is).
- **[done]** Accessibility in the 3D runtime: reduced motion and large text (keyboard-only play already worked). Phaser: the `accessibility` add-on above for the new seeds. **[done]** Phaser polish at four screen sizes with touch emulation (`scripts/polish-2d.cjs`): contrast, text size, cut-off text and touch targets are measured from the live scene. Fixed pipeline-wide: a rotate hint for landscape games on upright phones and a script that widens touch targets below 44 px into free space (`core/web_templates/prosper-rotate.js`, `prosper-touch.js`, injected by the merger). **[gap]** Small HUD text (7 to 10 px on a landscape phone) and tightly stacked choice or row lists (33 to 39 px) are layout work in the templates.
- **[done]** Performance budget for 3D: the play gate measures peak draw calls and triangles of the game's own pass for every template and fails `over-budget` (400 calls / 400k triangles); the gate also fails `addon-error` when a shipped add-on does not install or fails its self-test. Frame time stays advisory (software rendering).

---

## 10. Licensing and money

- Engine: **[done]** (section 1.3).
- Paid licence for the product, skill-pack and template sales, later a hosted tier.
- **[done]** Licence key check in the app (gate + verifier + activation service), release build ignoring every bypass variable (`make_release.py --strict`), pack signing (1.8). **Owner**: generate and commit the two public keys, run the activation service, set the Stripe secrets.
- **[done in code, needs the owner's accounts]** Store index and checkout for paid packs (1.9).
- **[later]** Hosted tier: accounts, usage metering, managed LLM keys option.
- **[draft]** Terms for users' generated games: `Docs/TERMS-draft.md` (needs a lawyer). Third-party attribution already ships with every build (`ATTRIBUTIONS.md`), and the licence audit now blocks bad asset licences by default in release builds.

---

## 11. Launch plan (target: before Oct 23)

Scoped beta, released as **v0.1.0**: Phaser + three.js, Godot "coming soon". The next update, v0.1.1 (section 13), is about specialised games.

1. **Content freeze list:** all **[done]** packs plus `management`, `narrative_ui`, `runner`, `survivors`, `breakout` (Phaser) and one more 3D template (city builder or space trader).
2. **Gates:** full-catalogue `regress` green, `validate` clean, all pytest suites green.
3. **Build:** release build, dev-mode bypass off, licence check on.
4. **Security:** key rotation done by the owner, no-secrets check in CI.
5. **Docs:** per-template README (knobs, how to play, credits) generated from manifests; attribution file shipped.
6. **Beta:** small invited group, collect failures, fix in the pipeline (never by hand). Scope decided 2026-10-04: Phaser 2D is the product (about 85% reliable in the benchmark); three.js 3D ships labelled experimental (about 55%; Arena 3D still fails). Testers bring their own keys: one paid key beats free keys (free tiers made builds take hours).
7. **Store page + pricing** once the beta is stable.

---

## 12. Open risks

- Software-rendered gate is slow (3 fps); gate judges state, not smoothness.
- Idle/economy pacing, RPG and TD balance are tuned against bots, not humans; needs playtests.
- Asset licence proof depends on source pages staying available; cache the licence text with the kit (done) and keep copies.
- Medium/large composition (add-ons onto smalls) is unproven for 3D.
- Godot and Roblox stay parked until v0.1.2 and v0.1.4; do not promise dates.

---

## 13. v0.1.1: specialised games (month one after launch)

Launch is **v0.1.0** (Phaser 2D plus experimental three.js, template-first). **v0.1.1** is the first monthly major update, planned for about one month
after launch. Theme: **specialised games**, meaning games with their own mechanics that no template covers. Today templates build fast and look good,
but a custom game goes through the raw unit pipeline, and that is where Prosper is weakest.

Evidence (conductor DB, 2026-10-04 to 10-09): 108 projects, 304 build runs, 84 games reached the play gate and only 9 passed on the first gate. By
last verdict, 62 are playable (Phaser 42 of 51, three.js 20 of 33). 14 of the 22 failures are `game-error`. 736 repair rounds were run across 72
projects. The head-to-head benchmark's raw run (templates off) has not yet produced a playable game, but that run was disrupted by provider limits,
so it is not evidence about the pipeline either way.

Work, in this order:
1. **First-try pass rate.** Group the failed games by cause, starting with `game-error`, and fix each cause in the pipeline, a template or a prompt.
   Never hand-fix a game.
2. **Fewer repair rounds.** Track rounds per build and drive the average down.
3. **Custom mechanics on top of a close template.** The decomposer picks the nearest template and adds or replaces units for the new mechanic, instead
   of building from nothing. Needs a pass over the decomposer, the add-on mechanism and the merger.
4. **A fixed specialised-games benchmark.** 20 briefs for games with their own mechanics, run on every release, with the pass rate published.
5. **More good builds recorded.** Every playable build, plus its repairs and failed gates, goes into the training export. A 1B to 2B model needs
   roughly 500 good, varied builds for a first real run (our estimate, about 8 times what exists today); see `Docs/PROSPER-2B-DATASET.md`.

Exit criteria (proposed, owner to confirm): at least 40% first-gate pass and at least 80% total pass on the 20-brief set, with both numbers measured
on a fresh run, not on games the pipeline was tuned against.

Rules: ship date fixed, scope flexes. Three weeks building, one week hardening. Weekly patch releases carry fixes only.

### 13.1 Carried over (also deferred on purpose; take what fits the theme, the rest moves to v0.1.2)

- **Generated 3D props.** The generators (TripoSR, SDXS, Tiny-SD under `conductor/asset_gen/`) work end to end again, and a mesh is now a whole,
  recognisable object (robot, crate, canister, race car), but still lumpy. To do: trim the floor slab each mesh keeps from its source picture,
  pick the backdrop by testing what the image model obeys (SDXS ignored "magenta", follows "white"), compare SDXS and Tiny-SD on the same eight
  prompts, then turn `PROSPER_ASSET_GEN` on by default for props no kit has. Hero assets (ships, cars, platforms) stay on the Kenney 3D kits.
- **Breakout Plus art.** `curated_kits` maps the `breakout` genre to the space-shooter kit; give it a kit that fits (Puzzle Pack paddles, balls, bricks).
- **3D decomposition.** Genres like `platformer_3d` fall to the generic fallback, which adds `core_gameplay` and `ui_system` on top of the LLM-planned
  units, so the integration unit has two players and two HUDs to reconcile. Recognise the 3D genres in the decomposer.
- **Custom providers.** Add a settings form for `/api/providers/custom` and let Jules (the OpenCode repair agent) use a user's own provider.
- **Integration unit model.** Codestral writes a stub for `integration_pass` that ignores the entry file; hcn Kimi-k3 does it properly but is flaky. Pick a default strong model for integration (a paid key) and make `PROSPER_STRONG_PROVIDER` a documented setting.
- **Re-merge published 3D games** after the HUD page-colour fix; confirm the integration prompt now stops duplicate HUDs and visible game-over buttons.
- **Arena 3D** still fails the import contract (28 of 29 units approved); trace the integration unit's failures.
- **Verify** the favicon fix against the 3D play gate (Platformer 3D and Arena 3D failed on `/favicon.ico`) once the server has loaded it.
- **Sandboxed gates and agents (InstaVM, optional).** InstaVM runs untrusted code in hardware-isolated microVMs (sub-200 ms start, persistent volumes,
  snapshots, default-deny egress, secret injection; free tier $50 of credit). Offer it as an opt-in backend (`PROSPER_SANDBOX=instavm`, local stays the
  default) for, in order: the play gate (headless Chromium starved on a loaded 4-core box and made 3D gates flaky), Jules and other generated-code
  execution (isolation plus keys kept out of prompts), asset generation (TripoSR/SDXS weights live in the VM image, not on each tester's machine),
  build state that survives a server restart (volumes and snapshots), and public URLs for beta testers. Measure the cost per build before promising
  anything, and rotate the InstaVM key that was pasted in chat first.

---

## 14. v0.1.2 and later (one major update a month; order is a proposal)

| Version | Theme | Content |
|---|---|---|
| v0.1.2 | Godot 3D | Fix the `godot.arena_3d.small` export and the gate leniency, install a Godot binary in CI (none is installed here), three more templates, then take Godot off "coming soon". The gate (`conductor/godot_play.py`) and the Godot wirer already exist. |
| v0.1.3 | Live editor plugin | Prosper writes into an open Godot editor: add scenes and scripts, run the game, read errors back and fix them. Builds on the v0.1.2 gate. |
| v0.1.4 | Roblox 3D | `roblox.arena_3d.small` is a seed only. It needs a play gate (`conductor/roblox_verify.py` is the start) and a publishing story. Check Roblox account and creator terms first; Studio does not run on Linux, so testing goes through Roblox's cloud API or a person with Studio. |
| v0.1.5 | Roblox Studio plugin | Same live loop as the Godot plugin. |
| v0.1.6 | Dedicated graphics models | Hosted 3D and sprite generation first (one provider), then a consistent art style per game. Self-hosting needs a GPU box and licence checks that are not done. |
| later | Multiplayer and publishing | Hosted publish links, subscription sign-in, online rooms, community template packs, opt-in build donation for training data. |

No dates are promised for either engine. These estimates are not measured: a template batch of about ten takes one to two days; Godot export,
gate and three templates three to five days (needs the binary); the plugins one to two weeks each.

---

## 15. Billing and sales changes (parked on 2026-10-15; not started, not for the 10-20 launch unless the owner says so)

1. **Paystack: switch from test to live.** Owner enters the live keys in the activation service's environment (never in git or chat). Today the account accepts only naira, so a dollar charge is refused (`Docs/OWNER-LICENSING.md`, "Card payments (Paystack)"). Check this before going live. Test one real small payment end to end, then refund it.
2. **Download first, pay at activation.** The site stops asking for payment before the download. People download the build for their system, then buy their PIN when they want to activate. Needs: site download buttons without checkout, the in-app activation screen linking to checkout, and a decision on what an unactivated build can do (a limited trial, or nothing until activated).
3. **Team subscription, 5 seats.** One purchase, five seats. Needs: a seat count on the licence, the activation service counting activations per licence and refusing the sixth, a way for the owner of the team licence to release a seat, and a price and renewal rule (Paystack subscription plan).

Open questions: trial behaviour for item 2; seat transfer and release rules and the team price for item 3; whether the one-off PIN and the subscription both stay on sale.
