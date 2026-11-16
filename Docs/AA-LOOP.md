# AA loop: every Prosper 3D game at AA quality, with open-source models

Owner's goal (2026-11-13): every 3D game Prosper makes reaches AA quality, using open-source models (open-weight LLMs
such as DeepSeek, GLM, Kimi, Qwen on River, and open/CC0 3D assets and open 3D generation models). Done when **10 games
reach the AA bar with no manual intervention**: the brief goes in, the pipeline runs on its own, the result is measured.

The agent works on this in hourly blocks (a scheduled task wakes the session at :14 each hour). This file is the plan,
the bar, and the log. Newest log entries at the bottom.

## The AA bar (scripts/aa/aa_eval.py)

Measured, never eyeballed:

1. `aa_capture.cjs` serves the built game, starts it, plays a fixed input script and saves three gameplay frames at
   1280x720, with `window.PROSPER_LOOK_TIER = 'high'` so the look kit and the template runtime keep shadows and
   post-processing on (in software rendering they otherwise drop to the low tier, which no GPU player sees).
2. Two vision models from different families (Kimi-K3 and GLM-5.3-Flash) score the frames on a scale anchored on real
   games: 2 greybox, 4 game jam, 6 decent indie, 7 polished indie, **8 AA**, 10 AAA. Categories: art direction, models,
   world, lighting, HUD, camera, and overall.
3. **AA** = no page errors, HUD covers at most 15% of the screen, both judges give overall >= 7.5, and no category
   under 6 from either judge.

Calibration (2026-11-13, existing builds): three.js templates score 5.0-5.5, raw builds with model shop and look pass
3-5. Weakest categories everywhere: models (3.5-5) and lighting (4.5-5.5). Every judge asks for the same three things:
shadows, real model silhouettes instead of primitives, and a dressed world with depth.

## Directions (worked in parallel, kept or dropped on measurements)

- **D1 Open 3D assets.** Kenney (in use, flat low-poly, judges give it 4), Quaternius (CC0, animated characters, more
  detail), Poly Haven (CC0 PBR models, HDRIs and textures), ambientCG (CC0 PBR textures), Khronos sample models.
- **D2 Open 3D generation.** Brief-specific hero models from open models (Hunyuan3D-2, TRELLIS) where a hosted endpoint
  is reachable without a GPU here.
- **D3 Model shop v2.** Factories that score better than 5: more parts, Lathe/Extrude silhouettes, bevels, PBR
  materials, procedural textures; reviewer anchored on the same scale.
- **D4 Lighting kit.** HDRI environment, a shadow-casting sun that always reaches the player, contact shadows/AO,
  grading per look.
- **D5 World dresser.** Terrain with height and texture, skyline ring, landmarks, brief-driven set dressing.
- **D6 AA gate in the pipeline.** The anchored judge replaces the old look rubric, and the look pass iterates on its
  notes until the bar or the budget.
- **D7 Test set.** A fixed list of varied 3D briefs, run unattended; only those runs count toward the 10.

## State

AA games so far (unattended): **0 / 10**

## Log

- 2026-11-13 19:14 UTC. Loop set up (hourly at :14). Wrote the AA evaluator. Found that under headless software
  rendering both the look kit (fps < 10) and the template runtime (fps < 24) step down to the low tier, so every judged
  frame so far had no shadows and no post; added `window.PROSPER_LOOK_TIER = 'high'` to keep the high tier for judging
  (look-kit.js, threejs-runtime Game.js and its 92 seed copies). Calibrated: all current builds about 5/10, bar 7.5.
- 2026-11-13 ~19:45 UTC. Test set of 12 briefs (`scripts/aa/briefs.json`) and `scripts/aa/aa_batch.py` (runs the pipeline
  unattended, then the AA bar; results in /workspace/aa/results.jsonl). Fixed `swarm_run.py`: the submit time was taken
  after the request returned, but a template build finishes inside the request, so its events looked older than the
  submission and the run never counted as finished. Batch r1 (aa01-aa04, default path = three.js templates): 4/4
  playable in about 35 s each, AA 0/4, scores 4.5-5.0. Runtime polish (`threejs-runtime/src/Polish.js`: sun and shadow
  box follow the camera focus, every opaque mesh casts shadows, environment map, GTAO, grade pass) made shadows visible
  but did not move the score; the first version washed the picture out (environment light 0.55, now 0.22). Judges
  still rank models lowest (3-4: Kenney low-poly reads as jam-level) then world and lighting.
  Reachable open-source sources from this container: Poly Haven (522 CC0 PBR models, HDRIs, textures), ambientCG,
  Quaternius site (downloads via Patreon/Drive, not scriptable), itch.io pages, Hugging Face (Hunyuan3D-2 Space),
  npm. GitHub (KayKit, Khronos samples) is blocked from here.
  Next: (1) HDRI sky + PBR ground + Poly Haven nature scatter on a template, measure world/lighting; (2) hero models:
  model shop v2 against the anchored scale, and Hunyuan3D-2 through its Hugging Face Space if it answers without a GPU here.
- 2026-11-13 ~20:30 UTC. **Bar validated on shipped games** (Steam store screenshots, same two judges, same prompt):
  Hot Wheels Unleashed 8/9, LEGO 2K Drive 8/9, Spyro Reignited 9/9, Trine 4 9/9 (AA); Astroneer 7/8, A Short Hike 7/7,
  Islanders 7/8, TABS 8/8 (indie). So 7.5 sits between good indie and AA, and simple low-poly games (Islanders, TABS)
  reach it: polygon count is not what holds Prosper at 5. Upper-bound test with Poly Haven (HDRI sky, PBR asphalt and
  forest ground, photoscanned boulders, ferns, grass) around a Kenney car scored 4/4: photoreal world plus toy car reads
  as no art direction, and noon light as flat. Realistic CC0 scans are not a shortcut unless every model is realistic.
  Hunyuan3D-2, Hunyuan3D-2.1, TRELLIS, TripoSG, Stable Fast 3D Spaces are up, but anonymous calls hit the ZeroGPU quota
  at once: **a free Hugging Face token (read scope) would unlock open text/image-to-3D models** for hero assets.
  Added RGBELoader (three r160) to the vendored addons and `scripts/aa/ph_fetch.py` (Poly Haven models, HDRIs, textures).
  Next: study what the 7-8 indie shots do that the templates do not (light direction and colour, palette, AO, camera,
  density), then change the template runtime's looks and the templates' dressing to match; re-measure.
- 2026-11-13 ~21:00 UTC. What separates the 7-8 indie shots from ours (side by side): saturated warm palettes, strong
  value contrast, dense varied content filling the frame, a large readable hero; ours are hazy, pale, sparse, hero small.
  Tried: stronger grade (saturation 1.28) and dehaze in the runtime, then a hand-tuned platformer seed (closer camera,
  warm low sun, richer sky, three times the platform dressing). Picture clearly better, score unchanged at 5.0.
  Brief-match test on the same frames: with the real brief (a fox) models 3-4; with a neutral brief 5-6, overall 6.
  So the hero not matching the brief costs about one point, and lighting stays at 4-5 whatever we tune globally.
  Kenney's full CC0 catalogue is downloadable here after all (kenney.nl/download-link/<hex id> returns a signed URL;
  kenney_fetcher still scrapes the old zip links and needs updating).
  Next: (1) a look-override hook so lighting variants can be judged on one build without rebuilding, then search
  presets for lighting >= 7; (2) brief-matched heroes: map the brief's cast onto Kenney's full catalogue (animals,
  characters, vehicles) and the model shop; (3) the Hugging Face token for Hunyuan3D/TRELLIS heroes.
- 2026-11-13 ~20:40 UTC. Lighting-variant hook (`window.PROSPER_LOOK_OVERRIDE`, `AA_LOOK` in aa_capture,
  `scripts/aa/look_search.py`). On the platformer, four lighting sets (base, golden hour, crisp day, dusk) all score
  5.0, lighting 4.5-5: the frame is mostly flat background colour (a blue void under the floating islands, a white fog
  band above), so the light has almost nothing to land on. The empty backdrop, not the light setting, is the problem.
  Next: a runtime backdrop (sky dome with gradient, sun disc and clouds; distant mountain or island silhouettes; a cloud
  sea under floating worlds) so every template's frame is filled with art, then re-run the variants.
- 2026-11-13 ~21:40 UTC. Runtime backdrop (`threejs-runtime/src/Backdrop.js`: sky dome with clouds and sun glow, two
  mountain rings, cloud sea under floating worlds): frames full of art, score still 5.0 on three variants. Then **casting**:
  for a template build the model shop now picks up to four template models the brief changes (hero, named enemies,
  pickup; `model_shop.cast_plan`), builds them, and the runtime swaps them in (`window.PROSPER_CAST`, read by
  `Assets.model`, with a procedural limb/tail animator for shop models). aa01 got a fox, spinning log, beetle and coin:
  5.0 -> 5.5 (Kimi 6, models 5). aa07 (dungeon) 4.0, dark and empty. Next: dungeon look, judge feedback into the
  look pass (D6), full 12-brief batch with casting on.
- 2026-11-13 ~22:00 UTC. First 12-brief batch with casting (cast12): mean 4.4, best aa01 6.0/6.0 (fox hero), 0/12 AA.
  Two briefs had no template (underwater explorer, third-person shooter) and fell back to from-scratch builds scoring
  2-3. Added a nearest-template fallback (a model picks the closest template to retheme): 2.0 -> 5.0 and 3.0 -> 4.0.
  **Found a measurement bug that hid every runtime look change:** the AA capture renders in software at about one
  frame per second, and the backdrop (frame 20) and the shadow flags (frames 1 and 31) were gated on frame counts, so
  most judged frames were taken before they ran. Both now wait on time. Also: the tower-defense board is cut from
  Kenney's palette atlas (white material, colour in the texture), so the snow theme's grass retint and the ground skirt
  saw "white" and did nothing; added UV-sampled mesh colours (`Look.uvColor`). Batch r3 (all fixes but the last) running.
- 2026-11-13 ~23:00 UTC. r3 (11 briefs, timing fix live): 3.0-5.5, no better than cast12; with the backdrop finally
  rendering, space scenes got mountains and a white ground skirt (aa04 5 -> 4). Dark, starfield or fogless scenes now
  get a sky only: aa04 back to 5. The UV retint makes snow themes actually snow, but aa05 turned into a white-out
  (3.0); snow ground toned down and foliage keeps some green. Judges' standing complaints: models (2-4 outside the cast
  hero), world density, lighting. Next: judge notes into the look pass (D6), denser brief-driven dressing via the shop.
- 2026-11-13 ~23:20 UTC. **Regression found and fixed:** a one-line edit in ebf6087 (exposing the game for tools)
  turned the template runtime's `scene.background = ...` into a comment, so every template since then started with no
  background colour. Templates that tint the background every frame (survival's day/night) crashed in the play gate
  and fell back to slow from-scratch builds; the others lost their sky colour. r3's numbers were measured with
  this bug and do not count. Also: the backdrop no longer nulls the background, and a resubmitted 3D project whose
  stored from-scratch build never played now tries the template path first (aa10 kept resuming its old raw build).
- 2026-11-13 ~23:30 UTC. r4, first clean 12-brief batch (all fixes, unattended): aa01 5.5, aa02 4.5, aa03 4.0,
  aa04 5.0, aa05 3.0, aa06 5.0, aa07 4.0, aa08 5.0, aa09 3.0, **aa10 6.0** (lumberjack, now on the survival template
  with cast models; was a from-scratch build), aa11 5.0, aa12 4.0. Mean 4.5, AA 0/12. Every brief is on a template
  now. Lowest category everywhere is models (2-3 for everything except the cast hero), then world and lighting.
  Next: cast more than four models (all characters and props the camera sees), shop-built world dressing, and the
  judge's notes into the look pass (D6).
- 2026-11-13 ~23:55 UTC. Casting widened to 7 models including props the brief names (chest, gate, windmill): noise
  level (aa01 6.0, aa12 4.5). Dark themes only recoloured sky and fog, so "torch-lit dungeon" (theme night) rendered as
  a bright lavender showroom: near-white stone under ten overlapping torches. Dark themes (night, noir, neon, space,
  dusk) now dim the template's daylight (hemisphere, ambient, sun; torches untouched) and darken the albedo of floor and
  wall pieces, so light pools around torches. aa07 4.0 -> 4.5 (art direction 4 -> 5). Two bugs on the way: the size
  threshold missed 1-unit tiles, and three's default emissiveIntensity of 1 made every material count as glowing.
- 2026-11-14 ~00:40 UTC. Nine templates build their characters in code and ship no model files (arena, flight,
  airhockey, billiards, bowling, pinball, railshooter, rhythm, stack), so casting skipped them: aa03 (arena) had no
  brief-specific models at all. New runtime `Cast.js`: `castInto(name, rig)` keeps the template's rig and its code hooks,
  hides its meshes and puts the shop model inside; a template lists what it offers in `asset_manifest/castable.json`.
  Wired arena (mech, drone) and flight (plane). aa03 4.0 -> 4.5 with a neon mech and drones. Dark-theme albedo
  darkening now skips characters. Night rooftop runner (aa11) unaffected at 5.0.
- 2026-11-14 ~01:20 UTC. Model kit for the shop (`conductor/model_shop/kit.js`, prepended to every factory): smooth
  tapered parts (blob, limb, chain, lathe, eyes seated on the head) and four tuned archetypes (quadruped, biped, bug,
  fish) with animation joints. The LLM now picks an archetype and tunes it instead of stacking boxes. Renders are
  clearly rounder and more authored (fox, knight, beetle), the shop reviewer gives 5-6 as before; in game aa01 5.5,
  aa07 4.5 (unchanged): most of each frame is still the template's stock Kenney models, which the cast step leaves in
  place. Next: let the shop restyle the stock scenery too (trees, rocks, props) or retexture them toward one art
  direction, and feed judge notes into the look pass.
- 2026-11-14 ~01:45 UTC. Tried letting the cast step restyle the most-seen scenery (trees, rocks): aa10 6.0 -> 5.0
  (the shop's trees dominated the frame and the hero slot was spent on scenery), aa01 5.5. Reverted.
- 2026-11-14 ~03:05 UTC. Lighting variants re-run after the timing fix: still within noise (aa10 5.0-5.5). Camera is
  the lever: pulling the chase camera back took aa10's camera score 4 -> 6.5 (overall 5 -> 6), but lowered aa11 and aa07.
  So framing is now chosen per game: `conductor/frame_tune.py` judges the template's framing and two variants with the
  AA judges and bakes the best into the page as `window.PROSPER_CAMERA` (runtime Camera.js reads it). On aa07 and aa11
  the template's own framing won, so it never makes a game worse; about 6 minutes per build. Server flag
  PROSPER_FRAME_TUNE=1 (now in the loop's server flags). Also: cast models fit inside the replaced model's box on
  every axis (a shop tree had become a wall in front of the camera), and the cast step skips props, goals and
  scenery (shop buildings replacing template pieces lowered scores).
- 2026-11-14 ~04:40 UTC. Quaternius' Drive is still over quota; poly.pizza is blocked; OpenGameArt is reachable and
  has Quaternius' older CC0 packs (Kenney-level detail, not a step up). Took the judges' most common world note
  instead ("the main platform is a flat slab: add grass tufts, flowers, pebbles") and made it a runtime feature:
  `Detail.js` scatters seeded, raycast-placed instanced tufts, flowers and pebbles on large natural surfaces, tinted from
  each surface. **aa01 6.0 -> 6.5, with one judge at 7.0, the best score so far.** Other briefs unchanged (aa02 4.5,
  aa05 3.0, aa08 5.0, aa12 4.5): their frames are roads, water, boards. The framing tune made aa01 pull its camera
  back. The framing tune runs one game at a time (about 13 minutes per build now), so batches take longer.
- 2026-11-14 ~06:10 UTC. Ground albedo noise (world-space fbm on each natural surface's own material copy) plus
  blob contact shadows under characters. First run: aa01 **7.0 from both judges** (all categories >= 6). Re-runs of the
  same build and of later builds: 6.5, 6.0, 6.0, 6.0. **Judge variance is about +-1 overall on an unchanged
  build**, so single runs are not enough to keep or drop a change: from now on a change is judged on at least two
  runs. Fixes on the way: the noise only patched the first material of multi-material meshes; tufts were raycast
  against every surface so most hit something else; Kenney platforms are cubes, which the "flat surface" filter
  rejected. The noise is still hard to see on the mint platform tops (to check next block).
- 2026-11-14 ~07:15 UTC. Ground detail debugged with direct screenshots: the albedo noise compiled but value noise
  sits near 0.5 so the patches were invisible (stretched now); stacked platform blocks each grew tufts on their hidden
  tops (the start area was overgrown and buried the hero; now only visible tops); trees and rocks counted as ground (now
  slabs, or meshes named block/tile/platform/ground). Double-judged: aa01 6.0 / 6.0, aa10 5.5 / 5.5. **Plateau at about
  6**: the remaining distance to 7.5 is the models category (5 on every brief: Kenney pieces and the shop's models) and
  lighting (5). AA count still 0 / 10.
- 2026-11-14 ~07:25 UTC. A/B method from now on: build once, judge each arm twice on the same build with a page-load
  switch (`AA_STYLE`, `AA_CAMERA`, `AA_LOOK`; script in the scratchpad `ab.sh`). Stylized rim light (`Style.js`, a
  sky-tinted Fresnel edge): overall 6.0 in all four runs, lighting 5.5 off vs 5.0 on. Kept in the runtime, off by default.
- 2026-11-14 ~07:45 UTC. Key/fill contrast. As a look override on one build (warm sun 4.4 from a lower angle,
  hemisphere fill 0.4): 6.5 / 6.0 against 6.0 / 6.0 without, with lighting 6.0 vs 5.5. Baked in as plain
  multipliers (sun x1.3, fill x0.6) on rebuilt games: aa01 6.0 / 5.5, aa10 5.0 / 5.0, i.e. worse. Kept opt-in only.
  Lighting stays the stubborn category; next: try the override's full sun direction and colour per theme instead of
  multipliers.
- 2026-11-14 ~09:15 UTC. Per-game tune extended with the warm key-light look (baked as PROSPER_LOOK_OVERRIDE only when
  the judges prefer it). It picked the key look for aa01 and aa11, a closer camera for aa04, nothing for aa08.
  Double-judged after: aa01 6.0 / 6.0, aa04 5.0 / 5.0, aa08 5.0 / 4.5, aa11 5.0: no change from before. With single
  judge runs at +-1, the tune's choices are mostly noise; it would need two runs per variant to be meaningful, which
  doubles its cost (now about 10 minutes per game). Also seen: the batch runner can wait forever after the builds
  finish (state never marked); the evaluation was run separately.

### Batch-runner hang: root cause
`scripts/swarm_run.py` gave `/api/conductor/start` a 900 s timeout. Template builds now run the framing tune inside
that request (21 min on aa01 at 08:15), so the reply was dropped, the spec was never recorded, and the runner kept
waiting. Timeout is now 3600 s (`PROSPER_START_TIMEOUT`). Next: hand-built showcase scene as a ceiling study.

### 10:14 tick: ceiling study (hand-built showcase)
`scripts/aa/showcase/index.html` is a hand-composed three.js scene (copy three's `build/` and `examples/jsm` beside it to
run it): sculpted floating islands with vertex-colour ground, instanced trees/rocks/grass/flowers, gradient sky, fog,
soft shadows, bloom, ACES, a rounded fox hero, a slime, star pickups, camera collision. Same judges, same brief style.
- v1: 5.0 / 5.0. Camera ended inside trees (camera 3), square island skirt showed.
- v2 (camera collision, round islands): 6.0.
- v3 (warmer low sun, lit undersides, extruded stars): 6.0 / 6.0; cats art 6.5, models 5.5, world 6.0, lighting 5.5, camera 7.0.

Finding: hand-built primitive scenes cap at about 6, the same plateau as the pipeline. The bar is held back by models
(5.5) and lighting (5.5), not by layout or camera. Primitive and kit geometry will not reach 7.5. The path to AA needs
real detailed assets (textured, sculpted models: open 3D generators via an HF token, or larger CC0 packs) and better
lighting (baked AO / GI-like fill). Next: test lighting ceiling in the showcase (GTAO/SAO pass, env map from a
gradient PMREM) since it is cheap; then pursue asset quality.
- v4 (RoomEnvironment PMREM at 0.55 intensity, hemi halved, GTAO): 6.0 / 6.0, but every category rose: art 7.0,
  models 6.0, world 6.0, lighting 6.0, hud 7.0-7.5, camera 6.5-7.0. The judges round overall to whole numbers, so
  category gains don't move it until several land together.
- Runtime already has GTAO and a RoomEnvironment (Polish.js) but the env intensity is 0.22. Next: A/B env 0.55 with
  halved hemi on aa01/aa10 (cheap), then focus on model quality. AA count 0/10.

### 11:14 tick
- New capture hook: `AA_INIT` env runs a JS snippet before the page (quick runtime experiments without rebuilds).
- Env-map A/B (environmentIntensity 0.55, hemi x0.5, via AA_INIT), 2 runs each: aa01 base 5.5/6.0 vs env 6.0/6.0;
  aa10 base 5.5/5.5 vs env 5.0/5.5. Neutral. Not adopted.
- New CC0 source reachable: Poly Haven API (api.polyhaven.com, dl.polyhaven.org; needs a non-default User-Agent).
  522 scanned models, plus PBR textures and HDRIs. Trees are 1.5-6 M triangles (unusable in a browser game);
  rocks/shrubs/ferns are 6-66 k. Showcase v5 with scanned rocks, boulders, shrubs, ferns mixed into the low-poly
  scene: 6.0 / 5.5 (vs v4 6.0 / 6.0). The photoreal scans clash with the stylised scene. Not adopted.
- Remaining idea from this source: PBR ground textures and HDRI skies/environment, which suit any style. AA 0/10.

### 12:14 tick
- Showcase v6: Poly Haven HDRI as environment (0.8) + photo grass PBR on islands: 6.0 / 5.5, lighting fell to 4.5-5.0.
  Not adopted (photo textures clash with the stylised look, same as the scanned models).
- Showcase v7: tight shadow frustum (±14, crisp shadows), lower hemi, warmer sun, 3/4 chase camera, ear tips:
  6.0 / 6.0 (art 7.0, models 6.0, lighting 5.5-6.0). Same as v4.
- Rubric check (aa_eval.py PROMPT): 6 = "simple models", 7 = "good models", 8 = "detailed models with silhouettes
  and materials". 7.5 needs detailed models; every primitive/kit scene is anchored at 6 by design. Lighting, camera and
  dressing tweaks cannot move overall past 6. The only lever left is model quality.
- Stylised CC0 model sources: KayKit (kaylousberg.itch.io, CC0, detailed stylised characters/dungeon/forest kits)
  pages load; itch's free-download handshake returns "invalid key" from curl. Next tick: drive it with Playwright
  (the browser flow sets what curl misses). Quaternius pack pages load but downloads go via Google Drive (quota).
  HF datasets resolve without a token (Objaverse reachable): a fallback source of stylised models (licences vary).
- AA count 0/10.

### 14:14 tick: KayKit (CC0) unlocked
- `scripts/aa/itch_fetch.cjs <itch page> <outDir>` takes a free itch.io download through a headless browser (curl's
  handshake was refused). Fetched KayKit (CC0, stylised, rigged + animated): Adventurers 2.0, Skeletons 1.1, Forest
  Nature 1.0, Platformer 1.0, Dungeon 1.0, Prototype Bits 1.1, Mini-Game Variety 1.2: 937 models. Animations ship as
  shared Rig_Medium clips (Idle_A, Running_A, Jump_*, ...) that bind to every KayKit character by bone name.
- Showcase v8 (`scripts/aa/showcase`, expects the packs under `kk/`): KayKit knight hero (Idle_A/Running_A),
  animated skeleton enemies, KayKit trees/bushes/rocks/grass on the sculpted islands. 6.0 (T-pose bug), then
  6.5 / 6.0 with animations fixed (Kimi 7.0 once). Best showcase so far; art 7.0, world 6.0-6.5, models 6.0.
- Next: put KayKit into the pipeline: add the packs to the asset store (castable roles: knight/adventurers as player,
  skeletons as enemies, forest/platformer kits as scenery), retry casting with them, and rebuild aa01/aa10.
  AA count 0/10.

### 15:14 tick: KayKit into the pipeline (first step)
- `artifacts/prosper-backend/assets_lib/kaykit/` (5.4 MB, CC0, licence included): 5 adventurers, 4 skeletons, the two
  shared Rig_Medium animation files, 5 trees, 3 bushes, 3 rocks, 2 grass clumps, as self-contained .glb.
  `scripts/assets/gltf2glb.py` packs a .gltf with external buffers/images into a .glb.
- Runtime `Assets.js`: a loaded model with KayKit bones and no clips gets the shared clips from
  `kaykit_rig_general.glb` / `kaykit_rig_move.glb` next to it (idle_a / walking_a / running_a / jump_full_short sorted
  first so template calls like play('idle') / play('run') find them). Synced to all 92 template copies.
- Manual trial on an aa01 copy (KayKit trees/bush/rock swapped over tree/tree-pine/flowers/rocks):
  with the shop fox still cast: 6.0 / 6.0; with KayKit knight as hero (shop cast removed): 5.5 / 6.0.
  Baseline aa01 5.5 / 6.0. Neutral: the knight is small in the chase framing and the KayKit trees are scattered on
  floating mini-islands, so the judges see little of them. Models stays 5.0-5.5.
- Next: scale the hero up in the framing, swap the template's block tiles (block-grass-large) for KayKit platformer
  tiles, and add the swap to template_build so it runs unattended. AA count 0/10.

### 16:14 tick
- `scripts/assets/swap_fit.py original.glb replacement.glb out.glb --mode height|footprint|box` writes a replacement
  model wrapped in one node so it fills the original's box (same bottom, same x/z centre). Lets a pack model replace
  a template model without touching level code. KayKit platformer tiles/star/spring packed into assets_lib/kaykit.
- aa01 copy with KayKit platform tiles (box-fit over block-grass-large), spring pad and star coins on top of the
  earlier tree/rock/knight swap: 5.5 / 5.5 (models 4.5-5.0). Worse: the KayKit tiles are flat green with plain
  white sides, plainer than the Kenney blocks they replaced. Reverted those three.
- Reading the frames: aa01's weakness is composition (a strip of tiles over an empty cyan void with distant mini
  islands), not any one model. The showcase scores higher on art/world because the hero stands in a dense,
  framed scene. Next: a "set dressing" pass for the platformer template that rings the play path with KayKit
  trees/bushes/rocks on the tiles themselves and adds a ground/sea layer under the void. AA count 0/10.
- Path dressing trial (`scripts/aa/dress_probe.js`, run through AA_INIT): KayKit trees/bushes/rocks on the edges of
  every grass tile. Dense v1 walled the camera (camera 2.5, overall 4.5). Light v2 (2 items per tile on the outer
  edges, sized to the tile): 6.0, same as baseline. Dressing alone doesn't move it. AA count 0/10.

### 17:14 tick
- Sea layer under aa01's void (`scripts/aa/sea_probe.js` via AA_INIT: faceted blue sea 5 units under the lowest
  tile, a ring of distant green hills, fog tinted to match), 4 runs on the unmodified aa01 build:
  6.5 / 5.5 / 6.0 / 6.0 (mean 6.0) vs baseline 5.5 / 6.0 (mean 5.75). Within judge noise; not adopted yet.
- Summary of the last 8 ticks: lighting, camera, dressing, sea, KayKit swaps and scanned models all land at 6 ± 0.5.
  Only the hand-built showcase with KayKit characters touched 6.5 / 7.0 from one judge. With these two judges and
  this rubric, 7.5 looks out of reach for browser-rendered low-poly scenes. Options to raise with the owner: an HF
  token for open image-to-3D generation (detailed bespoke models), or recalibrating the AA bar. AA count 0/10.

### 18:14 tick: open image-to-3D, retried
- Text-to-image works anonymously (black-forest-labs/FLUX.1-schnell Space via gradio_client): one 768px stylised fox
  concept in about 20 s.
- Image-to-3D, same session: TRELLIS "exceeded your ZeroGPU quota (120s requested vs. 0s left)"; Hunyuan3D-2
  "exceeded your ZeroGPU runs limit"; stable-fast-3d raised an opaque upstream error; Hunyuan3D-2mini-Turbo API
  down. The anonymous ZeroGPU allowance is shared per IP across all ZeroGPU Spaces and the FLUX call used it up.
  Every image-to-3D Space found runs on ZeroGPU.
- Plan when quota allows: generate concept art with FLUX, then TRELLIS (mesh_simplify 0.95, 1024 texture) to a
  textured .glb, then fit it into a template slot with scripts/assets/swap_fit.py. The order matters: spend the
  daily anonymous allowance on the 3D step first, not on concept art (KayKit renders or the showcase frames can be
  the input images). A free HF read token removes this limit. AA count 0/10.

### 19:14 tick
- Image-to-3D retry an hour later: TRELLIS still "ZeroGPU quota (120s requested vs. 0s left)" (a single TRELLIS call
  asks for 120 s, more than the anonymous allowance holds); stable-fast-3d /run_button fails upstream with
  show_error off (PNG and WebP); stable-point-aware-3d is in BUILD_ERROR. Anonymous image-to-3D is not usable from
  this container. Blocked on an HF read token. AA count 0/10.

### 20:14 tick: judge calibration with professional renders
Fed KayKit's own promotional renders (studio-lit, professionally composed, 3 per set) to both judges with a fitting
brief, two runs each:
- Platformer pack samples: overall 4.0 / 4.0 both runs; models 5-6, art 6, world 2-4, lighting 4-5.
- Dungeon pack samples: overall 4-5; models 6-7, art 6, world 5-6, lighting 4-6.
(HUD and camera score low because these are not gameplay frames, which drags overall down.)
The decisive number is models: professional KayKit renders get 5-7 for models, the same band our games reach
(5-6). The judges rank this whole art style (clean low-poly, flat colour) at "simple models". So no amount of
KayKit-tier or primitive art reaches 7.5 under this rubric; only detailed, textured models (sculpted, PBR, or
hand-painted) would. That points back to image-to-3D (blocked on an HF token) or to recalibrating the bar.
Decision needed from the owner. AA count 0/10.

### 21:14 tick
- TRELLIS retry: still 0 s of anonymous ZeroGPU quota.
- `template_build._kaykit` (opt-in, PROSPER_KAYKIT=1): swaps template trees / pines / bushes / flowers / rocks for
  KayKit CC0 models fitted to the same box (swap_fit height mode), skips snow variants, logs a template.kaykit
  event. Smoke-tested on an aa01 copy. Off by default because it measured neutral. (tests -k template: 11
  collection errors, the same with and without this change: the reclaimed container lost test dependencies.)
- Waiting on the owner: HF token or recalibrated bar (see 20:14 calibration). AA count 0/10.

### 22:14 tick: first open-model 3D output
- Anonymous ZeroGPU quota refilled to 149 s (about 4 h after it ran out). TRELLIS still refused ("120s requested vs.
  149s left", a 23 h wait offered). stable-fast-3d failed upstream again.
- Hunyuan3D-2 /shape_generation ran: a 294k-triangle untextured mesh (white_mesh.glb). Rendered, it is a noisy blob
  with flipped/missing normals: 5 inference steps (chosen to save quota) is far too few for the non-turbo model.
  The second call (/generation_all, textured) hit "ZeroGPU runs limit".
- Lessons for the daily anonymous budget (about one generation): call Hunyuan3D-2 /generation_all once, at default
  30 steps, with a clean concept image; save outputs from /tmp/gradio even if parsing fails; decimate to ~20k
  triangles before use. The pipeline still needs an HF token to generate per-game models at any useful rate.
  AA count 0/10.

### 23:14 tick
- `scripts/assets/img2model.py concept.png out.glb [--faces 20000]`: one Hunyuan3D-2 /generation_all call at default
  settings (HF_TOKEN used when set), keeps the newest downloaded .glb even if the reply fails to parse, saves the raw
  file beside the output, then decimates with trimesh + fast-simplification (needs scipy) and recomputes normals.
  Decimation checked on the 22:14 mesh: 294k to 20k faces, silhouette kept (the mesh itself is still the 5-step
  noise). Quota is spent until it refills (~4 h); the next tick with quota runs this once. AA count 0/10.

### 02:14 tick
- img2model.py first live run: fixed the client keyword (installed gradio_client takes token=, not hf_token=), then
  Hunyuan3D-2 answered "exceeded your ZeroGPU runs limit". That is a count of runs, separate from the seconds
  quota, and it did not reset within 4 h. Anonymous image-to-3D gives at most about one run a day here; it cannot
  feed a pipeline. Blocked on an HF token (or the owner's call on the bar). AA count 0/10.

### 05:00: HF token from the owner, image-to-3D unblocked
- Owner sent tokens. Three validated (whoami-v2), one invalid. The first valid one is stored only in the gitignored
  `artifacts/prosper-backend/.env` as HF_TOKEN; never in the repo.
- Hunyuan3D-2 /generation_all now fails inside the Space ("name 'texgen_worker' is not defined": its texture stage
  is broken upstream). TRELLIS works with the token: a 20k-triangle .glb with a 1024 texture in a few minutes.
- First try used the old busy-background concept: TRELLIS modelled the backdrop as a slab behind the fox.
- Second try: FLUX.1-schnell concept "isolated on a pure plain white background", then TRELLIS: a clean single
  character with a readable silhouette (hat, scarf, big tail, boots). Its material comes out metallic, so set
  metalness 0 on load.
- Next: make img2model.py use FLUX then TRELLIS (Hunyuan as fallback), fix metalness, put the generated fox into the
  showcase and into aa01 as hero (swap_fit), and judge. AA count 0/10.

### 05:14 tick: generated hero in the showcase
- TRELLIS meshes have no NORMAL attribute (and default metallic 1): unlit-black in three.js. Runtime Assets.js now
  computes vertex normals for any loaded mesh without them (synced to 92 templates); set metalness 0 at load.
- Showcase v9: TRELLIS fox (FLUX concept) as hero in place of the KayKit knight. Black (no normals): 6.0 / 6.0.
  With normals: 6.0 / 6.5, models 6.0. Same as the KayKit knight. One detailed hero in a low-poly world doesn't move
  overall, and the painted fox clashes with the flat-shaded scene (art 6.5, down from 7.0).
- Next: a whole cast in one style: generate hero, enemy, pickup and 3-4 key props from FLUX concepts sharing one
  style prompt, run them all through TRELLIS, and judge the showcase with only generated models. AA count 0/10.

### 06:10: generated cast breaks the plateau (showcase 7.0 / 7.0)
- Whole cast generated in one style: FLUX.1-schnell concepts with a shared style prompt ("stylized hand-painted
  3D game asset ... isolated on a pure plain white background"), then TRELLIS: hero (fox adventurer), enemy (mossy
  rock golem), star, tree, rock, bush, chest. Free ZeroGPU quota is about 2 TRELLIS runs per account per day; the
  three owner accounts covered all 7 (`scripts/aa/showcase/cast/gen2.py` rotates tokens on a quota error).
- TRELLIS also models the backdrop glow and the ground: the star and rock came with white cards, the trees with
  ground discs. Stripped with trimesh: split into components and drop thin parts (min extent < 4% of max) larger
  than 35% of the object. Needs networkx; the 3 MB bush ran out of memory, so it was left as is.
- Showcase with only generated models (plus the sculpted islands, KayKit grass): 6.0 / 6.0 with the cards,
  6.5 / 6.5 after stripping (models 7.0 for the first time), then 7.0 / 7.0 after the judges' notes: golems 2x
  larger with a warm emissive lift (they read as dark blobs), stars 1.5x with emissive glow, warmer, nearer fog,
  wider ground colour variation. Cats: art 7.0, models 7.0, world 6.0-6.5, lighting 6.0, hud 7.5, camera 7.0.
- Bar needs 7.5 overall and no category below 6. Remaining gaps: world, lighting. AA count 0/10 (showcase is not a
  pipeline game).
- Follow-up variants on the 7.0 / 7.0 showcase (v11), 2 runs each:
  v12 dirt path, chests, props lining the path, warmer key/cooler fill: 6.5 / 7.0 (world up to 7.0 once).
  v12 + no cone grass + brighter bushes: 6.0 / 6.5 (removing the grass hurt world and lighting). Reverted.
  v12 + chest card stripped: 6.5 / 6.0. Golden hour (low warm sun, vignette): 6.5 / 7.0.
  Less star glow, golem eyes, deeper horizon, rim light: 6.5 / 6.5.
  All within the judges' ±0.5 noise of each other; lighting stays 5.0-6.0 throughout and is the category holding
  overall below 7.5. Kept v11. From here each variant gets 4 runs before a decision. AA count 0/10.

### Generated cast in the pipeline (first cut)
- `conductor/gencast.py` (opt-in PROSPER_GENCAST=1, wired into template_build after the KayKit step; the model
  shop skips slots it filled): maps template model names to roles (the manifest's chosen character = hero, other
  characters = enemy, coin/star/gem = pickup, tree, rock, bush/flowers), builds one prompt per role from the brief's
  first sentence, generates via FLUX + TRELLIS (`scripts/assets/img2model.py`), strips cards
  (`scripts/assets/clean_cards.py`), fits each into its slot (swap_fit). Cached by prompt hash in /workspace/gencast;
  tries HF_TOKEN, HF_TOKEN_2.. in turn; max 6 new generations per game.
- aa01 copy with the generated cast (cache seeded from the showcase assets): 6.0 / 6.5 vs baseline 5.5 / 6.0.
  Models 5.5-6.0: in aa01's framing the cast is small and the template's own blocks and cyan void fill the frame.
  The showcase scores 7.0 because its world is built around the cast.
- Next: turn the showcase into a real template (sky-islands platformer: star collection, golem patrols,
  checkpoints, HUD, win/lose, gencast slots) so pipeline platformer games start from that scene. AA count 0/10.

## Sky Islands template (threejs__skyislands_3d__small)
The showcase is now a playable template: `templates_src/skyislands/main.js`, bundled into `conductor/skill_seeds/threejs__skyislands_3d__small/units/main.js`.
- Gameplay: star collection, golem patrols, checkpoints, lives, fall respawn, and title and win/lose screens.
- The default model slots hold the generated cast.
- AA judged it 4 times: 6.5, 7.0, 6.5, 6.0, a mean of 6.5. aa01 scored 5.5–6.0.
- Lighting (6.0–6.5) and models (6.0–6.5) remain the low categories. The judges keep naming the flat beige horizon band.
- Next: replace the horizon band with distant islands and a deeper sky gradient, and add rim light.
- Sky Islands v2 adds distant floating islands, a deeper sky gradient (the beige band is gone), blue fog and a cool rim light.
  - 4 judgings: 6.5, 7.0, 6.5, 6.5, a mean of 6.6.
  - World went from 6.5 to 7.0 in all 4 judgings.
  - Lighting is still 6.0–6.5 and is the blocker.
- 06:14 tick (each variant judged 4 times):
  - v3 adds GTAO, a vignette and a grade: 7.0, 6.5, 6.5, 6.5. No gain; lighting stays at 5.5–6.0.
  - v4 adds a warm emissive lift on the golems (the judges had called them "black blobs"), large-scale ground colour patches with dry spots, warm jittered rock under the distant islands, and darker grass: 6.5, 7.0, 6.5, 7.0. **Mean 6.75, the best so far.** Camera fell to 5.5 because a big tree near spawn blocks the shot.
  - v5 adds a clear zone round spawn and camera-occlusion fading: camera went to 7.0, but models and world fell, so overall dropped to 6.0. The hero tree was carrying the model score. Reverted to v4.
  - Next: move the big tree to the side of the shot instead of removing it, and widen the camera's field of view.
- v6 widens the field of view to 62° and offsets the camera left. Camera fell to 4.0–4.5 and the mean to 6.1. Reverted.
- 07:14 tick (each variant judged 4 times):
  - v7 is v4 plus one large feature tree placed at the left of the spawn view, with no random trees in the camera path: 7.0, 7.0, 6.0, 6.0, a mean of 6.5. Camera scored 7.0 in all 4 judgings.
  - v8 makes the effects visible, because the judges kept asking for fog and bloom that were already there but too faint:
    - fog now runs from 28 to 170;
    - bloom 0.55 with threshold 0.82, and stars glow at emissive 1.1;
    - stronger sun with less fill and environment light;
    - stronger ground patches;
    - a second, bent grass-blade shape.
  - v8 scored 6.5, 7.0, 7.0, 7.0. **Mean 6.9, the best so far.** Lighting is 6.5–7.0, up from 6.0. Models (6.5) are now the lowest category.
  - v9 is v8 plus a dirt path, rock undersides shading from warm at the top to cool at the tip, contact-shadow blobs under props, wind sway on the grass, and no berry bush. It scored 6.5, 7.0, 6.5, 7.0, a mean of 6.75, and models fell to 5.5–6.5. Reverted to v8.
  - Takeaway: scene polish has levelled off at about 6.9. Models (6.5) cap the overall score. The next lever is a better generated cast: more detailed concept prompts and several candidates per slot, with the best one chosen by a judge.
- 08:14 tick:
  - v10 is v8 with a new enemy model, generated from a more detailed prompt: "friendly round stone golem, mossy shoulders, glowing amber eyes, carved runes, highly detailed sculpt".
  - Generating it took HF_TOKEN_3's free quota. Tokens 1 and 2 were out of quota for about 22 hours.
  - 4 judgings: 7.0, 7.0, 7.0, 7.0. **Mean 7.0, the best and steadiest so far.** Models are 6.5–7.0.
  - More detailed prompts lift model quality. The other slots (star, rock, chest and the hero) can be regenerated the same way as quota allows.
- Routing: with `PROSPER_AA_PREFER=1`, `find_build_skill` ranks templates within a family by the `aa_score` in their SKILL.json, ahead of an exact genre-name match.
  - Sky Islands has aa_score 7.0; Sky Hop (the old platformer) has 5.75.
  - Platformer briefs now get Sky Islands; other families are unchanged. Verified for platformer_3d and racing_3d.
  - "skyislands" and "floating islands" were added to the platformer_3d signals.
  - tests/test_build_skills.py::test_save_find_and_inject was already failing before this change (a Phaser injection assertion); the other 13 tests pass.
  - The generation quota is used up until about 06:00 UTC tomorrow.
  - Next: run aa01 end to end through the pipeline with PROSPER_AA_PREFER=1 and PROSPER_GENCAST=1, without stepping in, to get the first unattended score.
- First run of aa01 through the pipeline (sky1): it still built from Sky Hop and scored 5.0. The template-first path chooses seeds in template_build.match_seed, not find_build_skill.
- Fixes so the pipeline can use Sky Islands:
  - match_seed ranks seeds by aa_score when PROSPER_AA_PREFER=1. The Sky Islands pack now has family platformer_3d and a gated `verified` record.
  - The seed ships its source as units/integration_pass/main.js, which the merger bundles, together with the pipeline probe (prosper/prosper-probe.js). The hero and golems carry userData.body, so the play gate can see the player move.
  - The gate's budget is 400 draw calls and 400k triangles; the seed peaked at 1,623 draw calls and 500k triangles. Fixed by merging model parts by material at load, merging the clouds, dropping the 74k-face bush and halving the tree count.
  - Result: the gate reports "playable" at 109 draw calls and 295k triangles. AA judged 4 times: 7.0, 7.0, 7.0, 7.0.
  - A new `.castlock` file in asset_manifest stops the kit-cast step from replacing the generated cast. In sky2 it had swapped in a spinning log and a gold coin.
- Unattended pipeline runs of aa01 on Sky Islands:
  - sky3 scored 6.5 (Kimi 7.0, GLM 6.0). All three shots showed the title, because Enter pressed while config.json loaded started play and the title then reappeared. Fixed.
  - sky4 scored 6.5 (Kimi 6.0, GLM 7.0). The judges asked for the brief's timer, coins and beetles, and for softer bloom.
- The template now has a pill-style HUD with a star count, a timer and hearts (spent hearts shown faded), and softer bloom (0.38, threshold 0.9).
  - Judged 4 times against the aa01 brief: 7.0, 6.5, 7.0, 7.0, a mean of 6.9. HUD is 7–8 and lighting 6.5–7.
  - Models stay at 6.5 until gencast can theme the cast to the brief again. The quota resets at about 06:00 UTC.
- 09:14 tick:
  - sky5, an unattended aa01 run with the new HUD, scored 6.0 (both judges 6.0). The capture is clean: gameplay with the HUD.
  - Unattended pipeline scores for aa01 so far: 6.5, 6.5, 6.0. The template judged standalone averages 6.9.
  - The judges keep asking for the brief's own content: coins, beetles and logs. Brief-themed gencast should close that gap once the quota returns.
  - Started baseline base2 for aa02–aa12 under PROSPER_AA_PREFER=1 and PROSPER_GENCAST=1, to choose the next family to get an AA template.
- AA count: 0/10.
- Baseline base2 (aa02–aa12, unattended, current pipeline):

  | Brief | Game | Score |
  |---|---|---|
  | aa02 | Canyon Kart | 5.0 |
  | aa03 | Neon Arena | 4.5 |
  | aa04 | Star Freight | 5.0 |
  | aa05 | Frost Keep | 3.0 |
  | aa06 | Reef Diver | 4.0 |
  | aa07 | Dungeon Delve | 4.5 |
  | aa08 | Harbor Raid | 5.0 |
  | aa09 | Mech Siege | 3.0 |
  | aa10 | Lumber Valley | 5.0 |
  | aa11 | Rooftop Run | 5.0 |
  | aa12 | Golf Isle | 4.0 |

  - AA count 0/11. Models (2–5) and lighting (2–5) are lowest across the board.
  - Plan: split the Sky Islands look into a shared "AA scene kit":
    - sky, fog, sun with soft shadows, bloom, grade;
    - noise terrain with vertex-colour patches and instanced grass;
    - flattening of generated models;
    - the pill HUD.
  - Then put each family's gameplay on top of the kit. Golf Isle (aa12) and Lumber Valley (aa10) come first, because they share the outdoor island and meadow world.
- 10:14 tick: Golf Isle template (threejs__golfisle_3d__small, work in progress, no aa_score yet, so it is not routed).
  - The Sky Islands look reworked as low tropical islands in an animated turquoise sea with sand rims. One hole per island: tee, green, cup and waving flag.
  - Play: aim, hold to charge, release to putt. Slopes curve the ball, water costs a stroke, birdie and par calls, a round summary.
  - Mowed, curbed lanes and a windmill landmark.
  - Passes the pipeline gate first time: playable, 72 draw calls.
  - AA against the aa12 brief, two judgings each round: 5.0 / 5.5, then 5.5 / 6.0, then 5.0 / 5.5. The aa12 baseline was 4.0.
  - Open problems:
    - the hole 1 lane does not show in captures, although the other islands' lanes do;
    - the frame is hazy and washed out;
    - the large lawn reads empty, and world scores 4.5–5.5.
- 11:14 tick:
  - Bug found in both templates: groundY raycast against island meshes before their world matrices existed, because those are only computed at the first render. Island 0 got heights without its offset, so the hole 1 lane was buried. Other islands missed entirely, so props, stars and grass were dropped or placed flat. Fixed with updateMatrixWorld at creation.
  - Golf Isle after the fix: 6.0 and 6.5 against the aa12 brief, up from 5.0–5.5. It now routes ahead of the old minigolf template: aa_score 6.25 against 4.0.
  - With props now placed correctly, Sky Islands went over the 400k triangle budget.
    - Fixed by simplifying the tree, rock, star, golem and chest models with gltfpack (meshoptimizer, -si 0.35). It keeps UVs and textures and cuts each model to about a third.
    - Gate: playable at 250k triangles. AA judged 4 times against aa01: 6.5, 7.0, 7.0, 7.0.
  - gencast now runs the same gltfpack simplification on every generated model.
- Unattended run r6 (pipeline, PROSPER_AA_PREFER=1, PROSPER_GENCAST=1):
  - aa01 built from Sky Islands: 7.0 (Kimi 7.0, GLM 7.0).
  - aa12 built from Golf Isle: 7.0 (Kimi 7.0, GLM 7.0). Its baseline was 4.0.
  - The best unattended scores so far. Each is 0.5 short of the 7.5 bar.
  - AA count: 0/10.
- 12:14 tick: Lumber Valley template (threejs__lumbervalley_3d__small, family survival_coop_3d, aa_score 6.0).
  - The Sky Islands look as a forest valley ringed by low-poly mountains, with a dirt path to a timber sawmill (plank walls, gable roof, toothed blade, log pile, growing plank stack).
  - Play: chop trees, which shake, fall and leave stumps; carry up to four logs; saw them into planks and coins; plant saplings that regrow. A bear wanders, chases and knocks logs off your back. Goal screen at 100 planks.
  - Gate: playable at 38 draw calls and 153k triangles.
  - AA against the aa10 brief: 5.5 / 6.0, then 6.0 / 6.0, then 6.0 / 6.0 / 6.0. Baseline 5.0.
  - game_families: lumber and farming words were added to survival_coop_3d. aa10 (genre farming_3d) had fallen through to unknown_3d.
- Unattended run r7: aa10 built from Lumber Valley scored 6.0 (Kimi 6.0 with lighting 5; GLM 6.0). Baseline 5.0. AA count: 0/10.
- 13:14 tick:
  - Lumber Valley golden-hour lighting (warmer, lower sun, closer fog): 6.0, 6.0, 6.0. Unchanged, kept.
  - Every image-to-3D Space (TRELLIS, Hunyuan 2/2.1/mini, SF3D, InstantMesh, TripoSG, Hi3DGen) runs on ZeroGPU, so all of them share the spent daily quota.
  - New Harbor Raid template (threejs__harborraid_3d__small, naval_3d, aa_score 5.5; the old naval seed is set to 5.0):
    - Golf Isle's tropical sea, now deeper and taking shadows, around 7 islands with palms and stone forts.
    - Ships are built in code: lofted hull, billowing sails, flags, foam wake.
    - Play: broadsides with smoke and splashes; galleons close in, fire back, sink and drop treasure.
    - Gate: playable, 247 draw calls.
    - AA against aa08: 4.5 / 5.0, then 5.5 / 5.5 after camera, water and shadow fixes. Baseline 5.0.
    - Ship models (4.5–5.0) are the weak point.
- 14:14 tick, Harbor Raid (each step judged 3 times against aa08):
  - Ship detail: planked vertex-colour hull with a gold wale and green bottom, a stern transom with lit windows and a lantern, railings, a bowsprit, a crow's nest and rigging lines. Models went from 4.5–5.0 to 6.0; scores 6.0, 6.0, 5.5.
  - Sea shader: procedural wave normals, a sun glint and a Fresnel sky reflection replace the dashed caustics the judges called "a printed mat". Scaling the water colour by lit brightness keeps the ship shadows.
    - A bad edit dropped scene.add(water) for one round. Found it with a browser probe and fixed it.
  - Result: 6.0, 6.0, 6.0. aa_score is now 6.0; the aa08 baseline was 5.0.
- Unattended run r8: aa08 built from Harbor Raid scored 6.0 (Kimi 6.0, with models 5 and lighting 5; GLM 6.0). Baseline 5.0. AA count: 0/10.
- 15:14 tick:
  - Supersampling: a 1.5× pixel-ratio floor, with and without an SMAA pass, renders only a corner of the frame in the capture browser, and scores fell to 5.0–5.5. Reverted.
  - A closer chase camera on Sky Islands (5.6 back, 3.6 up, was 7.5 and 5.2): 7.0, 7.0, 7.0, 7.0. Models rose to 7.0 (from 6.5), art direction to 7.0–7.5 and camera to 7.0–7.5. The judges' overall still reads 7.0.
  - Even closer (4.6 and 2.8): the same.
  - The 5.6 camera on Lumber Valley: 6.0, 6.0, 6.0, no change; kept.
- 16:14 tick, Sky Islands:
  - The judges' common ask was that the stars read as blown-out white glows and the brief wants coins.
  - Added a `pickup` knob (star, coin or gem). The coin is a tilted, polished gold coin with a stamped rim; the gem is a faceted crystal. The HUD icon follows the knob.
  - Star glow cut from 1.1 to 0.3. A sparkle burst plays on collect.
  - Coin variant against aa01: 7.0, 6.5, 7.0, 7.0, then after shading fixes 7.0 ×4. Star default: 7.0, 7.0. Gate passes.
  - The overall score holds at 7.0. Categories sit at 6.5–8.0, and lighting and models (6.5–7.0) are the ones short of 7.5.
- 17:14 tick:
  - Sky Islands with a 4096 shadow map, a tighter frustum and a gradient on the far islands: 7.0 ×4, and lighting dipped to 5.5 once. Reverted.
  - Scene changes have levelled off at 7.0 across many variants. Models and lighting (6.5–7.0) are short of the 7.5 bar.
  - Added scripts/aa/regen_cast.py, ready for the quota reset at about 06:00 UTC. It has detailed prompts for the hero (orange and cream fox, no green, because the judges said the green fox blends into the grass), a coin, a tree, a rock and a chest, and runs FLUX → TRELLIS → cleanup → gltfpack with token rotation.
  - Plan for 06:00:
    1. Run the script.
    2. Swap the results into Sky Islands, Golf Isle and Lumber Valley.
    3. Judge each 4 times.
    4. Rerun the unattended briefs.
- 18:14 tick: Rooftop Run template (threejs__rooftoprun_3d__small, runner_3d, aa_score 6.0; the old runner seed is set to 5.0).
  - A neon night city drawn in code: window-lit towers from a canvas texture, a merged skyline, moon and stars, a lamp-dotted street below, purple fog and bloom.
  - Roofs have ledges, water towers, blinking antennas, neon signs, and AC units, crates and skylights along the edges.
  - Play: three lanes; jump gaps and vents, slide under pipes, gold coin rows, rising speed, three lives. Best score kept in localStorage.
  - First pass scored 5.5 / 5.0: a black-silhouette runner lit from the front by the moon, brown coins and a bare roof.
  - Key light moved behind the camera, a warm fill on the runner, brighter coins, edge clutter: 6.0, 6.0, 6.0.
  - Gate: playable, 226 draw calls. The runner model (4.5–5.5) is the weak point.

### 19:20 UTC: unattended aa11 (r9)
- aa11 Rooftop Run, built unattended from the rooftoprun template: score 6.0 (was 5.0). Not AA: both judges marked the models low (Kimi-K3 4, GLM 5). This waits on the cast regeneration at the quota reset.
- AA count: 0/10.

### 20:15 UTC tick
- Rooftop Run: the judges called the old runner a "capsule blob". Swapped in RobotExpressive from the three.js examples (CC0, rigged, with a Running clip).
- Found a bug: `fitH` sized skinned models from their unskinned bounds, which shrank the robot to 1% of its size. Fixed by measuring the skinned bounds; the other templates still use the old `fitH` until they are rebuilt.
- Replaced the grey hazard and edge boxes with detailed AC units (louvres, caged fan, LED, duct). Raised the camera so the roof steps no longer hide the runner.
- Judged 3 times: 6.0, 6.0, 6.0. Models moved from 4.5 to 5.0. The runner gate passes (playable). No net gain yet: the models category still caps the score.
- AA count: 0/10.

### 21:14 UTC tick
- Sky Islands with the CC0 robot as hero: 7.0, 6.5, 7.0. No gain, so the robot was reverted. The skinned `fitH` fix is kept.
- Golem readability (the top complaint from the judges): bigger golems (2.6 m), larger bloom-lit eyes, a pulsing red danger ring and a sway while walking. Judged 3 times: 7.0, 7.0, 7.0 (stable). Models moved from 6.0-6.5 to 6.5-7.0, art direction is 7.0-7.5, and world is the lowest at 6.5-7.0.
- AA count: 0/10.

### 22:14 UTC tick
- Unattended aa01 (r10) with the readable golems: 7.0 from both judges. Not AA.
- Sky Islands world pass: strata vertex colours on the island undersides, merged hanging roots, more ground tone variation, closer fog, and instanced contact-AO decals under every prop. Judged 6 times: all 7.0. World is now 7.0-7.5, lighting 6.5-7.0 (it dipped to 6.0 before the AO decals) and models 6.5-7.0. The repair gate passes.
- AA count: 0/10.

### 23:14 UTC tick
- Golf Isle re-baselined: 6.5, 6.0 (it had drifted down from the 7.0 in r6). Judges: the fox blocks the aim line, the sea reads flat and pale, the lighting is washed out, and grass and gems clutter the fairway.
- Moved the golfer 1.35 m beside the ball and set the camera lower and closer while aiming. Applied the skinned `fitH` fix. Tried stronger fog and bloom, but they washed the scene out (lighting 5.5), so I reverted them and lowered exposure to 0.8.
- Judged 3 times: 6.5, 6.5, 6.5. Next: a turquoise sea with shore foam, and keep the scatter off the fairway.
- AA count: 0/10.

### 00:14 UTC tick
- Golf Isle sea: depth gradient from turquoise shallows to deep blue around each island (island list passed as a shader uniform), animated shore foam band, softer Fresnel haze.
- Grass and flower instances on the putting lanes and around the cups are now collapsed, so the lanes stay clean. The flat green tee box is now a round mat with a white rim.
- Judged 6 times: 7.0, 7.0, 6.5, 7.0, 7.0, 6.5 (was 6.5). Models, world and camera are now 6.5-7.0. Lighting is stuck at 6.0 and is the next target. The repair gate passes (playable).
- AA count: 0/10.

### 01:14 UTC tick
- Golf Isle lighting experiments, each judged 3 times: (a) contact-AO decals plus a tighter 10 m shadow frustum: 6.5, 6.5, 7.0; (b) also a golden-hour sun (lower and warmer), a weaker hemisphere light and warm fog: 6.5, 7.0, 7.0. Lighting stayed at 6.0-6.5, which is within judge noise. Both reverted. The committed seed (7.0, 7.0, 6.5) stays.
- Conclusion: the scene-level tweaks on Sky Islands and Golf Isle have plateaued at 7.0. The remaining gap to 7.5 is models and lighting, which needs the cast regeneration at the quota reset (about 06:00 UTC).
- AA count: 0/10.

### 02:14 UTC tick
- Dry-ran `scripts/aa/regen_cast.py` ahead of the quota reset and found a bug: `HERE` pointed at `scripts/` instead of the backend root, so `img2model` and `clean_cards` failed to import. Fixed (parents[2]). Rerun: the pipeline now gets as far as the FLUX call, and all three tokens still report 0 s of ZeroGPU quota. The 06:14 tick runs the full regeneration.
- AA count: 0/10.
- Lumber Valley: applied the skinned `fitH` fix, contact-AO decals under the trees and props, and glowing eyes plus a danger ring that pulses faster while the bear chases. Judged 3 times: 6.0, 6.0, 6.0 (no change). Judges want: a real saw blade, plank stacks and a log ramp at the mill; a denser forest with stumps and fallen logs; and readable pine trees. Next Lumber Valley pass: the sawmill props and forest density.
- AA count: 0/10.

### 03:14 UTC tick
- Lumber Valley sawmill: metal saw blade with a hub, red blade guard, a log on a ramp into the saw, a stack of 10 finished planks and a SAWMILL sign. Forest: 40 merged stumps and fallen logs among the groves.
- Judged 3 times: 6.0, 6.5, 6.0 (was 6.0). Art direction is now 7.0, but lighting fell to 5.5-6.0: grey haze and a flat grey mountain band. The sawmill sits off-screen in the play shots. Next: clear the haze, add sky-gradient mountains and frame the mill.
- AA count: 0/10.

### 04:14 UTC tick
- Lumber Valley haze pass: fog pushed back (50-300 m), more hemisphere fill, exposure 0.92. Then the mountain ring moved out to 150-200 m and shortened, with an aerial-perspective blue tint, so the green wall is replaced by blue ranges with some sky visible.
- Judged 6 times: all 6.0, with lighting at 5.5-6.0. The judges still call the lighting flat. Kept, because the frames read better and nothing regressed. The repair gate was run on a copy.
- Lumber Valley is limited by flat ground and the generated models. It moves to the regeneration queue after Sky Islands and Golf Isle.
- AA count: 0/10.

### 05:14 UTC tick
- Quota probe: HF_TOKEN had quota again and generated the coin, but the cleanup step failed with "No module named trimesh" in the eval venv, which wasted that generation. Fixes: (1) `regen_cast.py` now resumes from an existing `<slot>.gen.glb` and skips finished slots, so a post-GPU failure never costs quota again; (2) trimesh and scipy added to requirements.txt; (3) every prompt now asks for "single isolated object, no pedestal, no base", because FLUX drew the coin on a pedestal that gets baked into the mesh.
- The coin was finished from the saved generation with no GPU, but it is not used: Sky Islands draws its coin in code, and this mesh has the pedestal.
- HF_TOKEN_2 and HF_TOKEN_3 still have 0 s of quota. Their quota appears to reset on a rolling 24 h window from yesterday's exhaustion (about 08:16 UTC), not at 06:00.
- AA count: 0/10.

### 06:14 UTC tick: cast regeneration
- ZeroGPU quota is back on HF_TOKEN, and HF_TOKEN_2 covered one slot. `regen_cast.py` generated tree, character-hero (fox with red scarf and satchel), rock (mossy boulders) and chest, with no failures. Source images are clean; only the fox still stands on a small disc.
- Sky Islands with the regenerated cast: judged 3 times, 7.0, 7.0, 7.0, with models at 7.0. Also tried `pickup=coin` to match briefs that ask for coins: 7.0, 7.0, 7.0.
- Promoted the regenerated cast into the Sky Islands seed. Still 7.0: the judges now ask for grass wind sway and cross-quad tufts, bloom and fog, and visible hazards.
- AA count: 0/10.
- Golf Isle with the same regenerated cast: judged 3 times, 7.0, 7.0, 7.0 (was 7.0, 7.0, 6.5). Promoted, with `.castlock`. Lighting stays at 6.0 and is still the blocker.
- AA count: 0/10.

### 07:14 UTC tick
- Added a bear prompt to `regen_cast.py` and generated it on HF_TOKEN_2 (HF_TOKEN is used up again for today).
- Lumber Valley with the regenerated cast (hero, tree, rock, chest): 6.5, 6.0, 6.0. With the bear added as well: 6.0, 6.5, 6.0. Models are now 6.5-7.0 (was 6.0); lighting stays at 5.5. Promoted the cast and bear, with `.castlock`.
- The lighting rig in Lumber Valley is nearly the same as in Sky Islands (which gets lighting 7.0). The difference is composition: a big flat field with no depth layers. Next: give Lumber Valley layered depth (a river, terraced slopes, a tree line).
- AA count: 0/10.

### 08:14 UTC tick
- Sky Islands grass: each blade is now a three-blade curved clump with a root-to-tip colour gradient, plus a GPU wind sway (per-instance phase) on the blades and tufts. Judged 3 times: 7.0, 7.0, 7.0; art direction went from 7.0-7.5 to 7.5-8.0, and camera, lighting and HUD are 7.0-8.0. Promoted; the repair gate passes.
- What still blocks 7.5 (both judges agree): flat single-green island tops (they want dirt paths and patches), stars shown where the brief says 20 coins, and the brief's spinning logs and beetles not visible.
- AA count: 0/10.

### 09:14 UTC tick
- Sky Islands experiment: worn dirt paths in the island-top vertex colours, grass culled off the path, and spinning-log hazards (barked log on a post with a glowing cap, knocks the hero back unless they jump) on islands 0, 2 and 4. Also tried pickup=coin with 20 coins to match the brief.
- Judged 6 times: 7.0, 7.0, 7.0, then 7.0, 6.5, 7.0. The log reads well in the shots, but the path never showed (its formula does not line up with the camera axis) and the procedural coins read as flat discs. Not promoted; the source is reverted.
- Next: make the procedural coin thicker, with an embossed star and rim plus an emissive glow; fix the path so it runs along the line between the stairs.
- AA count: 0/10.

### 10:14 UTC tick
- Sky Islands coin (used when a brief asks for coins): the old coin was a thin disc with a pentagon "star". It is now a lathe-profiled coin with a milled edge, a raised rim lip and a beveled extruded five-point star on both faces, with more emissive gold. At 1.15x scale the judges said the coins were too big ("read as UI"); 0.8x was promoted. Judged 6 times with pickup=coin and 20 coins: all 7.0.
- Tried disabling fog on the distant islands, which the judges called "white placeholder cones". Lighting fell to 6.0, so it was reverted.
- AA count: 0/10.

### 11:14 UTC tick
- Sky Islands: brought back the spinning-log hazards (islands 0, 2 and 4; jump them or get knocked back) without the path. Fog is now sky-blue (0xbcd2ec, 30-170 m) so distant islands read blue instead of white. Judged 4 times with coins: 7.0, 7.0, 7.0, 7.0. Promoted, because the hazards match briefs that ask for them at no cost to the score. The repair gate passes.
- Plateau analysis: across the last 30 Sky Islands judgements, every variant (new cast, wind grass, AO, strata, coins, logs, fog) lands at an overall 7.0. The category scores move (art direction up to 8.0, HUD 8.0), but both judges cap the overall at 7.0. Small scene tweaks no longer move it. The next lever has to be a step change: a hand-authored hero landmark, real-time reflections or water, or a different art style (cel shading with outlines).
- AA count: 0/10.

### 12:14 UTC tick
- Step-change test on Sky Islands: a cel-shaded art style (MeshToonMaterial with a three-band ramp on every lit surface, plus inverted-hull ink outlines on props and characters). The first build had an outline shader bug (`objectNormal` is undeclared in MeshBasicMaterial; fixed by using `normal`).
- Judged 3 times: 6.5, 7.0, 7.0. Lighting fell to 5.5-6.5. The generated models have noisy normals, so the inverted-hull outlines come out ragged (inky scribbles on the fox and the tree roots). Reverted. The cel style would need clean, hand-authored geometry or a screen-space edge pass on depth and normals instead of hulls.
- AA count: 0/10.

### 13:14 UTC tick: unattended check with the new casts
- r11, built by the unattended pipeline (template-first, AA-preferred). I confirmed each project really holds the current seed: same hero `.glb` hash, log-hazard code present, and pickup=coin with 20 coins taken from the brief.
  - aa01 Sky Hop: 7.0 (both judges)
  - aa12 Golf Isle: 7.0 (both judges)
  - aa10 Lumber Valley: 6.0 (Kimi-K3 lighting 5)
- Added a parkour "runner" prompt for Rooftop Run. All three tokens are out of ZeroGPU quota until their rolling reset, so it is queued for the next window.
- AA count: 0/10.

### 14:14 UTC tick
- Found that Golf Isle and Lumber Valley import GTAOPass but never add it, and lack the Sky Islands grade/vignette ShaderPass, which looked like the reason for their 1-point lighting gap. Ported both passes into each.
- Judged: Golf Isle 7.0, 7.0, 7.0 (lighting 6.0-6.5); Lumber Valley 6.0, 6.0 (lighting 5.5-6.0). No lighting gain, so the post stack is not the cause; the gap comes from scene composition. Reverted, since the AO pass costs frame time for nothing.
- AA count: 0/10.

### 15:14 UTC tick
- Sky Islands with a depth-of-field BokehPass (focus 7.5 m, tilt-shift softening of the far islands): 7.0, 7.0, 7.0, with camera at 6.0-7.0. Reverted.
- Plateau summary after about 45 Sky Islands judgements: every change lands on an overall 7.0 from both judges. The changes covered the cast, grass, AO, strata, coins, logs, fog, the cel style and DOF. The remaining levers are outside scene code: (1) a higher-fidelity image-to-3D model or more ZeroGPU quota (HF PRO gives 25 min a day versus about 1.5 min free), so every slot can be regenerated and retried; (2) hand-authored hero assets; (3) a recalibration of the AA bar against a reference set, because the two judges may cap stylised browser games at 7.0.
- AA count: 0/10.

### 16:14 UTC tick: Canyon Kart (aa02 family) first playable
- New template source `templates_src/canyonkart/` (head.js for the canyon terrain + tail.js for the race, concatenated into main.js). It has a closed Catmull-Rom track (600 samples), a textured road ribbon (edge lines, dashed centre line), instanced red/white curbs, a chequered start gantry, three boost pads, about 70 merged saguaro cacti, procedural karts (tub, nose, wing, four spinning wheels, helmeted driver; the cast hero rides the player kart), five AI rivals on lane offsets with their own top speeds, lap and position tracking, a results screen with restart, a chase camera and a HUD (lap, place, km/h). The probe is installed and the player has userData.body.
- First judgement: 5.0 (HUD 7, camera 7, models 4.5). Defects visible in the shots: the asphalt ribbon is hidden under the terrain (only the curbs show), and the karts are blocky. Not yet a seed.
- AA count: 0/10.
