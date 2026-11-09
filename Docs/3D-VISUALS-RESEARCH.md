# Making 3D builds look good on DeepSeek and GLM

Written 2026-11-09. Follows `GRAPHICS-PLAN.md`. Repo facts are from this repo; the experiment was run in a cloud container (headless Chromium, software WebGL), on River (`api.river.ai`) with `deepseek-ai/DeepSeek-V4.1-Flash` and `zai-org/GLM-5.3-Flash`. The sample is small (see section 4): treat the result as a direction, not a benchmark.

## 1. The question

A three.js build that matches a gated template looks good because a person made the template. A build with no template is written by the model from a text contract, and with DeepSeek or GLM it looks plain. What makes that second kind look good?

## 2. What others do

| Project | What gives it its look | Use for Prosper |
|---|---|---|
| [OpenGame](https://github.com/leigest519/OpenGame) (Apache-2.0, commit c9bea37) | 2D only: five Phaser template families (platformer, top-down, grid, tower defense, UI-heavy). The look comes from **generated image assets**: one `style_anchor` sentence is passed to every image call so sprites, tiles and backgrounds share a style, and long `design_rules.md` files per family say how to compose a scene. It has no three.js template. | The style anchor (one art direction, stated once, applied to everything) and per-family design rules. Not its 3D: there is none. |
| [threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills) (MIT, commit 8286774) | Agent skills. Its graphics skill's core rule: "Glow does not make primitives look AAA. Build authored forms first, then materials, then lighting, then effects." A material kit of named roles, a three-layer world, event-driven effects, a render budget table, and a ten-category scorecard with picture anchors. | The order (forms, materials, light, effects) and the automatic-failure list: fog, darkness, bloom or particles standing in for geometry. Prosper's contract asked for exactly that (see 3). |
| [game-forge-claude-skill](https://github.com/efeislekel/game-forge-claude-skill) (no licence file, commit 881af0b) | The same graphics references as above plus camera, level-design and game-feel modules in one skill. | Read only. No licence, so nothing is taken from it. |

No text was copied from these projects. The art card in section 5 is written for Prosper's contract.

## 3. What Prosper told the model

One line of the three.js contract in `conductor/builder.py` covered looks:

> Make it look good: emissive materials with bloom, a gradient sky, fog, coloured lights, particle bursts on hits, camera shake. Flat default-grey meshes are a defect.

It asks for effects and says nothing about shape, world layers, palette, HUD or camera.

## 4. The experiment

One model call writes the whole game as one `main.js`. Three ways of asking, same brief, same model:

- **A, current contract**: the production three.js contract, staged the way a raw build is (import map to the play-gate probe and `look-kit.js`).
- **B, contract plus art card**: A with an art-direction card (forms, world, materials, light, effects, HUD, camera) added.
- **C, runtime starter**: the model writes `main.js` on top of the template runtime (`Game`, `dress`, `Look`, `Assets`, `Ui`) and the Kenney platformer kit, from an API card. The runtime owns renderer, lights, sky, menus and HUD.

Briefs: *Timber Run* (third-person lumberjack, golden hour) and *Orchard Drone* (fly a drone over a village). Neither matches a template. Each frame was taken after about 15 seconds of scripted play at 1280x720. Frames: `Docs/benchmark-assets/3d-art-card-ab.jpg`.

| Model, brief | A current contract | B contract + art card | C runtime + kit |
|---|---|---|---|
| DeepSeek-V4.1-Flash, Timber Run | Runs. Forest is there, but the sawmill's emissive blade burns out to a white blob under bloom and hides the player. | Runs. Lumberjack with hat and axe, sawmill with chimney, path ring, flowers, stones, mountain backdrop, HUD bar with icons. Best of the three. | Runs. The `dusk` look leaves the ground almost black; the kit has no lumberjack, so the hero is a round creature. |
| GLM-5.3-Flash, Timber Run | **Blank page** (two page errors in its own HUD code). | Runs. Lumberjack with hat and beard, sawmill with log pile, HUD bar with icons. Camera sits too high. | Crashes part-way (`Pool` used with methods it does not have); ground and flowers only. |
| DeepSeek-V4.1-Flash, Orchard Drone | Runs. Village, pond, round trees, hills. Plain HUD box. | Runs. Dense pine forest, mountains, houses, HUD bar with icons. | Runs. Pale and sparse; the square edge of the ground shows against the sky. |

After the card was moved into the contract in place of the old line (the shipped form, section 5), both models were run once more on Timber Run: both ran, and both drew an authored lumberjack, a sawmill and a layered forest.

What this shows:
1. **The art card is the largest gain for the least work.** B was the best frame in all three rows, on both models, with no new failures.
2. **The old line caused a defect.** "Emissive materials with bloom" is what produced the burnt-out blade in row 1.
3. **The runtime starter is not ready for off-template builds.** It lost all three rows: `dusk` is too dark and `day` too pale for a model-built scene, the ground edge shows, a kit that does not fit the brief is worse than authored primitives, and a model learning a new API from a card misuses it. This contradicts the plan made earlier in this session ("unmatched requests should start from the runtime"); the evidence says fix the looks and the API surface first.
4. **`visual_score.py` richness did not track the result.** Row 1: A scored 80 (with the burn-out), B 72, C 67. Pixel statistics catch blank frames, not taste.

Limits: one sample per cell, three cells per arm, one viewer (the author of this note, not blind), software rendering (the runtime dropped to its low quality tier in some C frames, which removes its shadows and bloom). In the table's B cells the card was appended to a contract that still had the old line; the shipped form replaces the line. The full pipeline (several units, the merger, look-boost, the play gate, repair) was not run. `GLM-5.3` and `Kimi-K3.1-Pro` did not answer a non-streamed call within 15 minutes and are not in the table. `GLM-5.3-Flash` spent all 24,000 output tokens on reasoning until `reasoning_effort: "low"` was set.

## 5. What changed in the repo

- `conductor/look3d/art_card.md`: the card. `conductor/look3d.art_card()` returns it; `conductor/builder.py` puts it in the three.js contract in place of the old line. `PROSPER_ART_CARD=0` puts the old line back for a before/after run.
- `scripts/art3d_ab/`: the experiment (prompt arms, staging, capture). Keys come from `RIVER_KEYS`, never from a file.

## 6. Competitors on the same model

OpenGame was built from source and run headless on Timber Run with `DeepSeek-V4.1-Flash` through River. Two findings:
- It sends `reasoning_effort: "medium"`, which River rejects for this model ("Invalid inference request"). `.qwen/settings.json` with `{"model":{"generationConfig":{"reasoning":false}}}` fixes it.
- With that fixed it ran 107 seconds, copied its **2D Phaser top-down template** into the folder, wrote `GAME_DESIGN.md`, read its template files and stopped. No game code was written, and the template it picked is 2D. Its image-asset step was not exercised: River has no image model.

OhMyGame (`WhiteTowerAI/ohmygame`) was found but not run.

## 7. Next, in order

1. Run the 3D briefs of `swarm/specs/h2h-raw.json` through the real pipeline twice, `PROSPER_ART_CARD=0` and `1`, on DeepSeek units and GLM repair; compare gate pass rate and the blind A/B judge. Keep the card only if the gate rate does not drop.
2. One palette per build: the planner writes five colours and an accent into the brief every unit sees, so separate units agree (the card says "one palette"; several units cannot agree on one by themselves).
3. Runtime looks: brighten `dusk` (ground fill, exposure), give `day` more contrast, hide the ground edge (fog distance or a larger ground), then repeat arm C.
4. Runtime API card: document `Pool` and the HUD slots exactly, and add a blank starter seed so a raw build can begin from the runtime.
5. Run OhMyGame, and OpenGame with an image key, on the same briefs.
