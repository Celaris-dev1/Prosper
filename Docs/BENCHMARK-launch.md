# Launch benchmark (2026-10-15)

Successor to `BENCHMARK-prelaunch.md` (2026-10-04, five games per engine). That draft's providers, per-tester cost and pipeline-bug sections still stand. This report replaces its reliability numbers with larger runs.

**Definition (unchanged).** A tester submits a spec and ends with a game that boots, renders, reacts to input and has no console errors (the *play gate*), with no hand-fixing, inside the repair budget. "Plays" does not mean "looks good" and does not mean "is fun". Where this report also says a game *looks acceptable*, that is the author's reading of screenshots, not a blind rubric and not a human playtest.

## 1. Headline

| | Pre-launch draft (10-04) | Final 50-spec run (finished builds) | 2D swarm, all cohorts (finished builds) | h2h raw-pipeline rerun (10-15, 10 briefs) |
|---|---|---|---|---|
| Phaser 2D | 5 of 5 (quoted as "about 85%") | **13 of 19, 68%** | **50 of 70, 71%** | 6 briefs by title: 5 pass the gate, 1 fails |
| three.js 3D | 4 of 5 (quoted as "about 55%") | **13 of 19, 68%** | not run in the swarm | 4 briefs by title: 3 pass the gate, 1 timed out |

Read this carefully:
- The 85% and 55% in the launch video come from the 10-04 draft: n = 5 per engine, with the 3D passes landing only after fixes mid-run. The draft itself said the 2D figure was an upper bound and that 3D was unmeasured on the final pipeline.
- The larger final run puts both engines near 68%. With 19 finished builds per engine the 95% interval is roughly 45% to 85% for each, so the two engines are not distinguishable.
- The 2D/3D split of the rerun is by game title (b05, b06, b07, b10 are 3D; the other six are 2D). n is far too small to compare engines.
- **Recommendation:** publish about 70% for 2D and about 65% for 3D, with 3D marked work in progress, and change the video's numbers to match before posting. The video currently says 85% and 55%.
- These rates are the play gate. On the visual check in section 5, fewer games look acceptable than pass the gate (5 of 10 clean in the rerun, against 8 of 10 passing).

## 2. Setup and models

What produced the numbers in this report. Anything not listed here was not recorded.

| Item | Final 50-spec run and 2D swarm | h2h raw-pipeline rerun (10-15) |
|---|---|---|
| Pipeline | Prosper with all features on, templates as configured per cohort | Templates **off** (`PROSPER_TEMPLATE_FIRST=0`), every default-off quality switch **on** |
| Unit generation model | see `BENCHMARK-prelaunch.md` for the 10-04 run; later cohorts were not logged per model | **DeepSeek-V4.1-Flash** through the `river` provider pool: 397 logged calls, 5.52 M tokens, 313 minutes of model time across the 10 builds. The integration unit also ran on it in the logs |
| Repair agent ("Jules") | opencode/big-pickle by default | `a2a/glm-5.3-flash`, falling back to `opencode/big-pickle` after two hung requests (seen in the server log; not tallied per build) |
| Judge, vision and look-gate models | not recorded | not in the usage log; the switches were on but their model calls are not counted below |
| Parallelism | 5 to 10 builds at once | 5 at once (`SWARM_PARALLEL=5`) |
| Repair budget | 12 regeneration rounds, repair agent rounds as logged | runner cap 6 hours per build, 100 minutes without any event counts as dead |
| Licence | `PROSPER_SKIP_LICENSE=1` (dev switch) | same |

Switches on for the rerun: `PROSPER_BRIEF_GUARD`, `PROSPER_BRIEF_VISION`, `PROSPER_VISUAL_JUDGE`, `PROSPER_VISUAL_GATE`, `PROSPER_JUDGE_MODE=gate`, `PROSPER_LOOK_GATE=gate`, `PROSPER_CROSS_REFERENCES`.

Token counts above cover unit-generation calls only. Repair-agent, judge and vision tokens are not in `llm_usage.jsonl`, so total cost per game is higher than shown and was not measured.

## 3. Final 50-spec run

25 2D and 25 3D specs across 18 genres, built by the pipeline with all features on. State at the last snapshot (2026-10-09): 47 submitted, 38 finished (26 passed, 12 failed), 9 still in flight when the run stopped. Unfinished builds are excluded from the rates above; counting them as failures would give 26 of 47, 55%, as a floor.

| | Passed | Failed | Not finished |
|---|---|---|---|
| 2D | 13 | 6 | 5 |
| 3D | 13 | 6 | 4 |

Per genre (passed / failed): racing_3d 3/0, platformer_3d 2/1, dungeon_3d 2/1, arena_3d 2/1, city_builder_3d 2/1, survival_3d 2/0, space_trader_3d 0/1, strategy_3d 0/1, racing 1/0, side_view 3/0, management 2/0, top_down_action 2/1, turn_based 2/1, physics_toy 1/1, wave_defense 1/1, grid_puzzle 1/0, narrative_ui 0/1, top_down_adventure 0/1.

**Time and repair effort on passing builds:** 2D median 100 minutes and 2 Jules rounds; 3D median 134 minutes and 1 Jules round. Only 3 of 13 passing 2D builds and 1 of 13 passing 3D builds needed no repair, so the repair agent is part of the reliability.

**Failure reasons (12):** 6 "units never approved: integration_pass", 3 "gate failure after 12 regen rounds", 2 "merged to a non-game (dead stub or unresolved imports)", 1 "not playable (game-error)". Half of all failures are the integration unit, which is the same weakness the draft found.

## 4. 2D swarm, all cohorts

Builds run in batches by separate worker sessions, some on earlier pipeline versions. Finished builds only.

| Cohort | Passed | Failed |
|---|---|---|
| batch 1 (main) | 20 | 0 |
| baseline A / B1 / B2 | 5 / 2 / 3 | 5 / 3 / 6 (+1 timeout in B2) |
| swarm (main, current) | 1 | 1 |
| workers w1 / w2 / w3 | 3 / 3 / 13 | 0 / 0 / 4 |
| **Total** | **50** | **19** (+1 timeout) |

Batch 1 ran before the integration-unit fixes and is not comparable to the later cohorts. Excluding it leaves 30 of 50, 60%, which is the more conservative current-pipeline figure. Several cohorts still had builds in flight, so these rates will move. The w1, w2 and w3 rows were last tallied mid-run and were not refreshed for this report.

## 5. Head-to-head, raw pipeline rerun (2026-10-15)

Ten briefs, templates off, the raw generation pipeline only. This replaces the earlier raw row (0 of 10), which measured a broken setup, not the pipeline: it hit the Vyce four-request limit, then two keys ran out of balance, then the hcn channel began failing.

### 5.1 Per-game results

Wall time is measured from the runner's last submit of that build. The server and runner were killed several times by the container; each restart re-queued the unfinished builds and reset their clocks, so the times for **b01, b04, b05, b06, b07 understate real elapsed time** (they were first submitted 04:57 to 06:21 and resubmitted 08:45). Times for b02, b03, b08, b09, b10 are clean.

| # | Brief | Engine | Gate result | Wall time | Repair rounds | Unit-gen calls / tokens | Looks acceptable? |
|---|---|---|---|---|---|---|---|
| b01 | Match3 | 2D | passed | 68 min* | 1 | 39 / 475 k | **yes**, plays, clean |
| b02 | Breakout Plus | 2D | passed | 51 min | 1 | 50 / 669 k | yes, plays; dark bricks are hard to read |
| b03 | Survivors | 2D | passed | 32 min | 1 | 30 / 426 k | **no**: overlapping HUD text, ship vanishes after start, `rt.stats.setHp is not a function` |
| b04 | Tower Defense | 2D | passed | 82 min* | 2 | 42 / 828 k | **no**: plays, but a photo texture covers part of the map, HUD overlaps, `ProjectilePool requires a factory function` |
| b05 | Platformer 3D | 3D | passed | 71 min* | 2 | 49 / 674 k | yes, renders a scene with platforms and coins; coin counter stayed at 1/20 so winnability is unknown |
| b06 | Space Trader | 3D | **timeout** | 360 min* | 7 | 38 / 387 k | no, never rendered; its `prosper/three` folder lacks the `addons` files its code imports |
| b07 | Arena 3D | 3D | passed | 268 min* | 5 | 36 / 494 k | **no**: renders, but ground and scenery are almost black |
| b08 | Platformer | 2D | **failed**, "merged to a non-game (dead stub / unresolved imports)" | 92 min | 1 | 32 / 531 k | no, blank |
| b09 | Top-Down Racer | 2D | passed | 139 min | 3 | 32 / 428 k | **yes**, best of the set: car, laps, HUD, track all work |
| b10 | Racing 3D | 3D | passed | 86 min | 2 | 49 / 605 k | yes, car on a track, countdown and HUD (one early frame shows an `integration_pass` error, probably from before repair; not confirmed) |

\* time understated, see above.

Totals: **8 of 10 passed the play gate, 1 failed, 1 timed out.** Median time of the 8 passing builds is about 76 minutes (range 32 to 268; understated for 5 of them). Repair rounds across all ten: 25. Logged unit-generation tokens: 5.52 M (about 550 k per game, range 387 k to 828 k).

**Looks acceptable:** 5 of 10 are clean (b01, b02, b05, b09, b10). 3 run with visible bugs (b03, b04, b07). 2 are broken (b06, b08). A 6 of 10 count is defensible if you count one of the buggy ones. The gate passed b03, b04 and b07, so it does not catch these.

### 5.2 How the frames were taken

- 2D games: each game's `units/index.html` was served statically and driven in headless Chromium (boot, wait, key presses, clicks, later frame), screenshots saved at each step. See `Docs/benchmark-assets/h2h-2d-frames.png` (boot, after start, later).
- 3D games: the author's own headless capture of WebGL was unreliable (it showed black scenes that the pipeline's play gate did not), so the 3D verdicts use the **play gate's own saved frames** instead. See `Docs/benchmark-assets/h2h-3d-gate-frames.png`. b06 has no play frames because it never rendered.
- Nobody has played these games by hand.

### 5.3 All five entries (earlier 2026-10-10 run, plus the rerun)

Same ten briefs given to each entry. The Claude Code, OhMyGame and OpenGame rows are from the 10-10 run; the Prosper raw row is the 10-15 rerun above. They were not run on the same day or setup.

| Entry | Model | Games made | Games that run (play gate) | Time per game |
|---|---|---|---|---|
| Prosper, templates on | not recorded (one model call per game on a stock template) | 10/10 | 10/10, no console errors | 16 to 102 s |
| Claude Code | Sonnet 5.5 | 10/10 | 10/10 | about 40 s |
| Prosper, raw pipeline, templates off | DeepSeek-V4.1-Flash (units), GLM 5.3 Flash (repair) | 10/10 | **8/10** (5 look clean) | 32 to 360 min |
| OhMyGame | Sonnet 4.6 | 6/10 | 3 (b01, b07, b10); b01 and b07 menu only | 2 to 30 min |
| OpenGame | Sonnet 4.6 | 8/10 | 2, both menus only (b05, b07) | 4.5 to 17 min |

What the numbers do show:
- Prosper's template-first path is the fastest by far, and its games are the best looking of the five.
- Claude Code made ten games that all pass the gate in about 40 seconds each, but they look plainer than the Prosper template games.
- The raw pipeline now works, but slowly: minutes to hours per game, with repair rounds carrying the harder builds (b07 needed 5, b06 needed 7 and still timed out).
- On the play-gate measure the raw pipeline is ahead of OpenGame and OhMyGame. Their runs were earlier, on a different model, and some outputs were unbuilt source projects, so this is directional, not like for like.
- OpenGame used up to 6.8 M tokens for one game and OhMyGame's runs exited with code 1 on every game. Token counts are not comparable across entries.

What the numbers do not show, and must not be claimed:
- **"Prosper beats Claude Code."** The template games measure the template library, not generation. The raw pipeline is slower and passed fewer games than Claude Code on the gate. No blind single-rubric quality judgement across the five entries has been done.
- **Claude Code's 3D versus Prosper's 3D.** Claude Code's games were never viewed with the frame method used here, and its result was never split by 2D and 3D.
- **A like-for-like model.** The entries ran on different models (see the table).
- Prosper ran with the dev licence switch set (`PROSPER_SKIP_LICENSE=1`).

## 6. Run reliability notes

- The container killed the server and runner roughly every 30 minutes while idle during the rerun. Builds resume server-side after a restart (the log shows "resuming interrupted build"), but the runner loses its in-flight state and resubmits them. A held background job kept both processes alive from 08:36 onward.
- Disk was at 97% to 100% for most of the rerun. Regenerable caches (pip, npm, Remotion, Playwright profiles) were cleared once. No benchmark data was removed.
- At least one build (b06) hit hung model requests ("no progress for 4 min") and switched model to the fallback; the others were not checked. The runner's stall rule is 100 minutes without events, its hard cap is 6 hours.

## 7. How many builds exist

189 distinct project ids across the workspace, the verification set, the swarm results and the training exports (counted 2026-10-14). The h2h rerun added no new count beyond its 10 ids. Builds still running in worker sessions are not exported yet, so the true total is somewhat higher.

## 8. Own-model work (status, not a benchmark result)

- **4B assemble test** (build a full game from units and wire it): failed at integration, 0 of 5 units wired, no entry file, wrong game. The 2B showed the same pattern: both learned the unit format but not the integration step.
- **Retrain data for the 2B** is built: 1,835 training and 132 validation rows, about 31% integration, 10 held-out games excluded, uploaded as the private Kaggle dataset `prospernwo/prosper-train-v2`. The retrain itself has not run (GPU quota resets 2026-10-17). No results exist yet.

## 9. What is not in this report

- A blind, single-rubric quality judgement across the five entries (started, then stopped).
- Human playtesting: the owner played the draft's 2D games; the 3D games were judged only by the headless gate and screenshots.
- Per-tester cost, provider speed and the pipeline bugs fixed: see `BENCHMARK-prelaunch.md`. They were measured on the 10-04 run and not re-measured.
- Judge, vision and repair-agent token counts for the rerun.

## 10. Honest summary for the launch post

"Prosper builds a playable 2D game from a description about 7 times in 10, and a 3D game about 6 to 7 times in 10 (3D is work in progress). Playable means it starts, draws and responds; about half of the games from the raw pipeline also look finished. Failures are mostly the final integration step; a model trained for it is in progress."
