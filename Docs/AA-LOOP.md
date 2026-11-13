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
