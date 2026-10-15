# Launch benchmark (2026-10-15)

Successor to `BENCHMARK-prelaunch.md` (2026-10-04, five games per engine). That draft's providers, per-tester cost and pipeline-bug sections still stand. This report replaces its reliability numbers with larger runs.

Definition (unchanged): a tester submits a spec and ends with a game that boots, renders, reacts to input and has no console errors (the play gate), with no hand-fixing, inside the repair budget. "Plays" does not mean "is fun".

## Headline

| | Pre-launch draft (10-04) | Final 50-spec run (finished builds) | 2D swarm, all cohorts (finished builds) |
|---|---|---|---|
| Phaser 2D | 5 of 5 (quoted as "about 85%") | **13 of 19, 68%** | **50 of 70, 71%** |
| three.js 3D | 4 of 5 (quoted as "about 55%") | **13 of 19, 68%** | not run in the swarm |

Read this carefully:
- The 85% and 55% in the launch video come from the 10-04 draft: n = 5 per engine, with the 3D passes landing only after fixes mid-run. The draft itself said the 2D figure was an upper bound and that 3D was unmeasured on the final pipeline.
- The larger final run puts both engines near 68%. 2D is lower than the draft figure; 3D is higher. With 19 finished builds per engine, the 95% interval is roughly 45% to 85% for each, so the two engines are not distinguishable.
- Recommendation: publish **about 70% for 2D** (71% over 70 builds) and **about 65% for 3D, marked work in progress**, and change the video's numbers to match before posting. The video currently says 85% and 55%.

## Final 50-spec run

25 2D and 25 3D specs across 18 genres, built by the pipeline with all features on. State at the last snapshot (2026-10-09): 47 submitted, 38 finished (26 passed, 12 failed), 9 still in flight when the run stopped. Unfinished builds are excluded from the rates above; counting them as failures would give 26 of 47, 55%, as a floor.

| | Passed | Failed | Not finished |
|---|---|---|---|
| 2D | 13 | 6 | 5 |
| 3D | 13 | 6 | 4 |

Per genre (passed / failed): racing_3d 3/0, platformer_3d 2/1, dungeon_3d 2/1, arena_3d 2/1, city_builder_3d 2/1, survival_3d 2/0, space_trader_3d 0/1, strategy_3d 0/1, racing 1/0, side_view 3/0, management 2/0, top_down_action 2/1, turn_based 2/1, physics_toy 1/1, wave_defense 1/1, grid_puzzle 1/0, narrative_ui 0/1, top_down_adventure 0/1.

Time and repair effort on passing builds: 2D median 100 minutes and 2 Jules rounds; 3D median 134 minutes and 1 Jules round. Only 3 of 13 passing 2D builds and 1 of 13 passing 3D builds needed no repair, so the repair agent is part of the reliability.

Failure reasons (12): 6 "units never approved: integration_pass", 3 "gate failure after 12 regen rounds", 2 "merged to a non-game (dead stub or unresolved imports)", 1 "not playable (game-error)". Half of all failures are the integration unit, which is the same weakness the draft found. The integration-unit training set (672 verified rows) targets exactly this.

## 2D swarm, all cohorts

Builds run in batches by separate worker sessions, some on earlier pipeline versions. Finished builds only.

| Cohort | Passed | Failed |
|---|---|---|
| batch 1 (main) | 20 | 0 |
| baseline A / B1 / B2 | 5 / 2 / 3 | 5 / 3 / 6 (+1 timeout in B2) |
| swarm (main, current) | 1 | 1 |
| workers w1 / w2 / w3 | 3 / 3 / 13 | 0 / 0 / 4 |
| **Total** | **50** | **19** (+1 timeout) |

Batch 1 ran before the integration-unit fixes and is not comparable to the later cohorts. Excluding it leaves 30 of 50, 60%, which is the more conservative current-pipeline figure. Many of these cohorts still had builds in flight, so these rates will move.

## How many builds exist

189 distinct project ids across the workspace, the verification set, the swarm results and the training exports (counted 2026-10-14). Builds still running in worker sessions are not exported yet, so the true total is somewhat higher.

## What is not in this report

- The head-to-head benchmark against other tools (10 briefs, 5 entries) has no results yet. Do not claim a comparison.
- Human playtesting: the 2D games from the draft were played by the owner; the 3D games were judged by the headless gate and screenshots only.
- Per-tester cost, provider speed and the pipeline bugs fixed: see `BENCHMARK-prelaunch.md`. They were measured on the 10-04 run and have not been re-measured.

## Honest summary for the launch post

"Prosper builds a playable 2D game from a description about 7 times in 10, and a 3D game about 6 to 7 times in 10 (3D is work in progress). Failures are mostly the final integration step; a model trained for it is in progress."
