# Prosper graphics plan

Written 2026-10-18. Repo facts come from this repo; market and technique facts come from the web (links at the end). Most web sources are vendor blogs or READMEs, so they are marked as claims and have to be checked before anything ships.

## 1. Where Prosper is today

- **Plays is not looks.** In the launch rerun 8 of 10 briefs passed the play gate but only 5 of 10 looked clean; 3 ran with visible bugs the gate did not catch (`BENCHMARK-launch.md`, section 5). The visible weak spot is look, not whether the game runs.
- **Template-first already wins on looks.** In the head-to-head, Prosper's template games were the best looking of the five entries, and Claude Code's games passed the gate in about 40 seconds but looked plainer (`BENCHMARK-launch.md`).
- **A look layer already exists for both engines (corrected 2026-10-18; the first draft wrongly said Phaser had none).**
  - 3D: `runtime/Look.js` (named looks `day`, `dusk`, `night`, `neon`, `overcast`, `desert`, `snow`, `space`: sky, fog, sun, exposure, bloom) and the pipeline-owned `core/web_templates/look-kit.js` (EffectComposer, UnrealBloom, RoomEnvironment lighting, generated textures, auto-dress; `window.PROSPER_LOOK = false` turns it off).
  - 2D: `core/web_templates/prosper-look2d.js`, injected into every Phaser build by `add_rotate_hint` in `core/game_system_merger.py`: eight world themes (sky gradient, scenery backdrop, colour grade), a palette remap of drawn greens and blues to the theme, vignette, light saturation and contrast lift through the camera's colour matrix, fade-in. WebGL only.
  - What is **missing in 2D**: glow or bloom on the player and pickups, drop shadows, particles and screen shake on hit and collect ("juice"), a themed UI skin, whole-game style presets, and any check that a look made the game better (the layer has never been scored against a baseline).
  - What is **missing in 3D**: tone-mapping choice per look, shadow tiers, outline or toon options, SSAO, and the same "scored against a baseline" check.
- **A judging layer exists** (`conductor/judging/`): frame capture, a two-family vision critic, blind A/B comparison in both orders, a calibration script, and lessons fed back into builder prompts. It is advisory by default.
- **Assets:** Kenney CC0 kits and Poly Haven CC0 models with per-file licence records. Generated props are lumpy and parked.

## 2. What others do

| Project | Licence / activity | Art and look | Visual QA |
|---|---|---|---|
| [OpenGame](https://github.com/leigest519/OpenGame) | Apache-2.0; about 3k stars, 16 commits (page) | Template skill picks canvas, Phaser or three.js; assets come from the user's own image/video/audio keys | A debug skill runs the game and fixes errors; its visual benchmark ("Visual Usability", headless run plus VLM judge) is announced, not released |
| [game-exa](https://github.com/Ar9av/game-exa) | MIT; 4 stars, 34 commits | GPT Image 2 sprite sheets, tilesets, parallax; a **palette-enforcer** quantizes every PNG to a named 8-bit palette for one consistent style | Playwright playtester with pixelmatch plus a VLM check against the prompt; hitbox and manifest checkers |
| [threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills) | MIT | "AAA graphics" skill: models, materials, VFX, render polish; Tripo and Gemini for assets, procedural fallback | A visual scorecard with calibration anchors, canvas non-blank checks, colour entropy, edge density, luminance contrast, draw-call and triangle budgets; says helpers do not replace human review |
| [Gamehub](https://github.com/Flyvendedk799/Gamehub), [game-creator](https://github.com/PlayableIntelligence/game-creator) | Early | Phaser and three.js generation, Playwright QA | Basic |
| Rosebud, Cinevva, SEELE, Nilo, Roblox Cube | Commercial | Best 3D art comes from separate asset generators (Meshy, Tripo, TRELLIS), not the game builders (`MARKET-RESEARCH.md`) | Vendor claims only |

What this tells us:
1. **Nobody has a published, independent visual benchmark** for generated games. OpenGame's is promised. A measured one is a real differentiator.
2. **The one open project with a style-consistency mechanism is game-exa's palette enforcement.** Consistency across assets is a bigger part of "looks professional" than asset resolution.
3. **The scorecard idea in threejs-game-skills (cheap pixel statistics plus anchored human-rated examples) is the useful part of it.** The pixel statistics need no model call.
4. **Research cautions about VLM judges:** GameUIAgent found three runs of one model agreed but a panel of different models agreed poorly. Our two-family vote that never blocks on a split is the right design; keep it advisory and keep calibrating.

## 3. Techniques available

**three.js (3D)**
- Secondary sources say r183 renamed `PostProcessing` to `RenderPipeline` for `WebGPURenderer`, supports HDR output and a configurable output transform, and lets `MeshLambertMaterial` and `MeshPhongMaterial` use `scene.environment` image-based lighting, which gives low-poly scenes cheap environment lighting. **Verify against the official release notes.**
- WebGPU and TSL (shader language that compiles to WGSL and GLSL) are production-ready in the major browsers according to one January 2026 guide, with a WebGL 2 fallback. Treat as an evaluation item, not a launch dependency: our templates run on WebGL today and the play gate runs a headless Chromium.
- Stylized looks (toon ramps, outlines, flat shading, palette grading) were not covered by the sources; check the three.js examples directly.

**Phaser (2D)**
- Phaser 3.60 introduced an FX pipeline with Bloom, Glow, Shadow, Shine, Vignette, Pixelate, ColorMatrix, Gradient, Displacement and others, applied per game object or per camera. They are WebGL only, and Pre FX are the cheaper choice for heavy effects.
- Normal-map lighting for sprites needs normal maps packed in the same layout as the sprite sheet.
- Particles, screen shake, hit-stop and tween "juice" were not covered; these are engine basics and cheap to add in templates.

**Asset generation (licences, claimed by secondary sources, verify at the source)**
- TRELLIS.2 (Microsoft): MIT, image-to-3D.
- FLUX.1 schnell: Apache-2.0 (FLUX.1 dev is non-commercial).
- Hunyuan3D (Tencent): community licence that excludes the EU, UK and South Korea, and later versions are hosted only. Do not build on it.
- All of these need a GPU. Prosper is self-hosted on the user's machine, so generation is an optional, bring-your-own-key or opt-in feature, not a core dependency.

## 4. Principles for a stable plan

1. **The runtime owns the look; the model picks knobs.** This is the Look.js principle and it also reduces what a small model such as Prosper 2B has to write. No per-game graphics edits.
2. **One art direction per game, enforced mechanically.** A game gets one style preset (palette, outline, lighting, UI skin). Colours and assets are snapped to it (palette enforcement as in game-exa).
3. **Measure before changing.** Freeze the same 10 briefs, record a baseline, and score every change against it. Pixel statistics first (cheap, deterministic), then the blind two-order A/B judge, then human review for anything marketed.
4. **Every change is behind a switch and a regression baseline.** Use the existing screenshot baselines, a per-feature env flag, and the play gate as the safety net. A graphics change that drops the gate pass rate is reverted.
5. **Kits first, generation last.** Licensed kits give a consistent, safe look. Generated assets only fill gaps, and only from models with clean licences.

## 5. Roadmap

Each phase has an acceptance test and a rollback. Do not start a phase until the previous one meets it.

| Phase | Work | Acceptance | Rollback |
|---|---|---|---|
| 0. Baseline (before any change) | Re-run the 10 launch briefs and the 50-spec set; record gate pass rate, "clean look" rate (currently 5 of 10), pixel statistics per game, A/B judge rows. Freeze it as `BASELINE-graphics.json`. | Numbers recorded and reproducible | n/a |
| 1. 2D juice and glow (extend `prosper-look2d.js`) | Add what is missing: bloom/glow on player and pickups, drop shadows, hit and collect particles, screen shake, themed UI skin, all through Phaser FX and the existing theme system. No model code changes. | Clean-look rate on the 2D briefs rises from the baseline with no drop in gate pass rate; baselines updated deliberately | `window.PROSPER_LOOK = false` or a per-feature flag |
| 2. 3D look upgrade (extend `Look.js` and `look-kit.js`) | Tone mapping per look, shadow quality tiers, optional outline/toon pass, optional SSAO, per-look grading, mobile-safe budgets. Keep the WebGL path. | Same as phase 1 on the 3D briefs; draw-call and triangle budgets unchanged or better on the phone viewport | Per-look flags |
| 3. Style presets and palette | 6 to 8 whole-game presets (pixel arcade, neon, flat pastel, low-poly day, noir, ...) bundling palette, font, UI skin, look, audio mood. Add a palette enforcer for 2D assets. | Mixed-style defects drop in the critic's lists | Preset falls back to default |
| 4. Visual scorecard | Pixel-statistics checker (entropy, edge density, luminance contrast, blank/overlap), anchored examples, published method, run in CI on templates. | Reproducible and calibrated against anchors; judge calibration still passes | Advisory only |
| 5. Asset gap-fill | Optional generation of sprites and props using permissive-licence models, behind a setting, each file licence-recorded. Evaluate TRELLIS.2 and FLUX schnell; verify licences at source. | Generated props pass the critic as well as kit props | Off by default |
| 6. WebGPU / TSL evaluation | Prototype one 3D template on WebGPU with a WebGL fallback; measure. Decide after the data. | Wins on quality or performance without breaking the play gate | Stay on WebGL |

Rule: all work happens on the graphics branch. Nothing merges to the release branch until phase 0 is recorded and the change beats it.

## 6. What not to do

- Do not ask the model to write more render code. More generated code means more integration failures, which is already the main failure mode (`BENCHMARK-launch.md`).
- Do not claim "AAA" or compare to vendors until the blind comparison exists. Say what was measured.
- Do not use Hunyuan3D or any non-commercial model. Do not train or generate with output from providers whose terms forbid it.
- Do not make WebGPU a hard dependency; the play gate and many users' browsers run WebGL.

## 7. Open decisions for the owner

1. Baseline: the launch builds already exist, so work happens on the `graphics/look-v1` branch (own worktree) and is merged only if it beats the frozen baseline. Launch keeps shipping from the current branch.
2. Start with 2D or 3D? Recommended: 2D first. Most builds are 2D and the gaps listed in section 1 are larger there.
3. How many style presets at launch of the feature (6 to 8 suggested)?
4. Is optional asset generation in scope, or kits only for the first release?

## Sources

- OpenGame: https://github.com/leigest519/OpenGame
- game-exa: https://github.com/Ar9av/game-exa
- threejs-game-skills: https://github.com/majidmanzarpour/threejs-game-skills
- Gamehub: https://github.com/Flyvendedk799/Gamehub
- game-creator: https://github.com/PlayableIntelligence/game-creator
- three.js r183 render pipeline (secondary): https://app.cinevva.com/news/2026-03-18-threejs-r183-render-pipeline
- WebGPU + three.js migration guide (vendor blog): https://www.utsubo.com/blog/webgpu-threejs-migration-guide
- Phaser FX pipeline docs: https://docs.phaser.io/phaser/concepts/fx
- Phaser normal-map lighting tutorial: https://www.codeandweb.com/spriteilluminator/tutorials/how-to-create-light-effects-in-phaser3
- V-GameGym (visual game generation benchmark): https://arxiv.org/html/2509.20136v1
- GameUIAgent (VLM judge agreement): https://arxiv.org/pdf/2603.14724
- VideoGameQA-Bench: https://proceedings.nips.cc/paper_files/paper/2025/hash/db2cf8f479a96cb83329f5e193318a29-Abstract-Datasets_and_Benchmarks_Track.html
- Asset model licences (secondary, verify at source): https://www.3daistudio.com/blog/is-trellis-2-free-pricing-how-to-get-started, https://www.3daistudio.com/blog/trellis-2-vs-hunyuan-3d-differences-explained

## 8. Status 2026-10-18 (what landed)

- Phase 1 (2D juice): glow, shadow, collect burst, hit shake in prosper-look2d.js (PROSPER_FX=false or ?fx=0 turns off).
- Phase 2 (3D look): sharper shadows and a tinted fill light in Look.js. Pixel score unchanged; small visual change.
- Phase 3 (presets): two new whole-game looks, `noir` (grayscale) and `pastel`, in 2D, 3D, the brief-to-theme picker and look-boost. Total 10 looks. Palette enforcement beyond the existing colour remap is not built.
- Phase 4 (scorecard): scripts/visual_stage.py, visual_capture.cjs, visual_score.py. Full 2D baseline run in progress; not frozen.
- Phase 5 (asset generation): not built. Needs a GPU and licence checks; left off by design.
- Phase 6 (WebGPU): not evaluated. Bundled three.js is r160 and headless Chromium here has no WebGPU, so it cannot be tested in this container. Stay on WebGL.
