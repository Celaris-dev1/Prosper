# Pre-launch benchmark (2026-10-04)

Real games written from a plain description by Prosper's own pipeline (decomposer, unit builders, import-contract gate, merger, browser play gate, regen loop, Jules repair agent). No game was hand-fixed: every bug below was traced to the pipeline, a template, a skill, an asset or a pack and fixed there.

Prosper is self-hosted: each tester runs it on their own machine with their own provider keys. The numbers below are therefore per tester, not per shared server.

## Results

| Game | Engine | Result | Jules rounds | Notes |
|---|---|---|---|---|
| Pipeline Test Runner 2 | Phaser | playable | 0 | the only build that passed on the first gate |
| Bench Match3 | Phaser | playable | 2 | |
| Bench Survivors | Phaser | playable | 1 | |
| Bench Tower Defense | Phaser | playable | 1 | |
| Bench Breakout Plus | Phaser | playable | 1 | art uses the space-shooter kit (v0.1.1) |
| Bench Space Trader | three.js | playable | 3 | |
| Bench Space Trader v2 | three.js | playable | 2 | HUD text invisible until the page-colour fix |
| Bench Platformer 3D | three.js | playable | 9 | duplicate unstyled HUD and a visible PLAY AGAIN button (prompt fix pushed) |
| Pipeline Test Racer | three.js | playable | 2 | passed only after the merger stopped falling back to a unit demo |
| Bench Arena 3D | three.js | **not playable** | 0 | 28 of 29 units approved; integration unit fails the import contract |

All four published 2D games were played by the owner. The 3D games were played headless (screenshots and state) by the pipeline's author and passed the gate; they were not hand-tested by a person.

## Reliability number

Definition: a tester submits a spec and ends with a playable game that passes the play gate, with no hand-fixing, inside the repair budget.

- **Phaser 2D: about 85%.** 5 of 5 distinct games passed (n is small, so the true rate is lower than 100%). Only 1 of 5 passed without Jules, so the repair agent is part of the reliability, not an extra.
- **three.js 3D: about 55%.** 4 of 5 passed, but only after pipeline fixes landed mid-run, and the passes needed 2 to 9 repair rounds. The final pipeline has not been measured on a fresh batch. Label 3D experimental.
- **Beta launch with Phaser 2D as the product and 3D as an experimental extra: about 80% blended** (85% on 2D at 70% of builds, 55% on 3D at 30%).

"Passed the gate" means the game boots, renders, reacts to input and has no console errors. It does not mean fun. Plan for tester reports on polish.

## Per tester, from the measured run

- One build: about 79 successful LLM calls and about 400,000 tokens. Two builds: about 0.8 M tokens. Multiply by the tester's price per token for their cost.
- Elapsed time was long because the run used free keys: 115 to 250 minutes for 2D builds and 170 to 650 minutes for 3D under the slowest provider. A paid key is the main speed lever.
- Peak load is not a shared-server concern here. Each tester's machine runs its own builds.
- The 100-tester projection from the report script assumed 2 builds each: about 200 builds and about 80.7 M tokens across the whole beta, spread over 100 separate keys.

## Providers (measured)

| Provider | Result |
|---|---|
| NVIDIA GLM-5.3 | 99% ok, about 21 tok/s, p50 112 s per call. Carried most of the load; the bottleneck. Three keys attached at the end. |
| Mistral Codestral | 100% ok, about 107 tok/s, p50 14 s. Fast. Too weak for the integration unit (writes a stub that ignores the required entry file). Bigger Mistral models returned 429 and 403 on the free key. |
| hcn Kimi-k3 | 62% ok (500s, circuit breaker, handshake failures), about 86 tok/s when up. Used for integration units. |
| xkiro Mistral Large | 5% ok: the free daily token quota ran out (429). |
| siliconflow DeepSeek | 0% ok: 402, needs account credit. |
| OmniRoute | keyless `auto` failed with 403; installed, tested and removed. |
| Gonka | wired in, needs a key (not tested). |

Recommendation for testers: use one paid key (any OpenAI or Anthropic compatible provider through the custom-provider form) instead of free keys; add a second provider as fallback.

## Pipeline bugs found and fixed during the run
1. Merger appended a second `boot()` to a game that already started itself (BOOT FAILURE overlay). Fixed, and the play gate now fails on a boot-failure overlay.
2. Poly Haven returned unrelated models (a cassette player as a ship). Added a Kenney 3D kit tier and a name-relevance gate.
3. Generated meshes lost pale objects to the background key. Magenta backdrop and a conditional pale rule.
4. `/favicon.ico` 404 counted as a game error. Inline favicon in the generated page.
5. Syntax errors in an integration file made esbuild fail and the merger silently shipped a library-only bundle (no-boot). `ts_check` now reports parse errors.
6. A unit's standalone demo `main.ts` was re-exported by its barrel and ran inside the real game. Merger drops that line.
7. Integration code reading page elements the generated page never had (`#app`, a canvas held in a constants object). Merger stubs the ids it finds.
8. When the integration entry failed to bundle the merger fell back to a unit demo, which passed the gate as a game it was not (Racer). It now fails as itself, and unwired builds are not recorded as successes.
9. Unstyled HUD text was black on a dark page. Default text colour added; the 3D integration prompt now asks for self-styled overlays, one HUD, and a hidden game-over screen.
10. Custom providers: any user can add a base URL, key, model and OpenAI or Anthropic protocol.

## Open (v0.1.1)
3D generation polish (floor slab, magenta backdrop leftovers, Tiny-SD comparison), Breakout art, 3D decomposition by genre, a stronger default model for the integration unit, re-merge of already-published games after the HUD fix, InstaVM sandbox, Godot, Roblox.
