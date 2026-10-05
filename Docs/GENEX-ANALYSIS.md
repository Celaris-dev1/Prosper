# Genex desktop: analysis and what Prosper can borrow

Source: `genex-games/genex-desktop`, branch `dev`, commit 51b79ab, version 0.1.2, MIT licence.
Read in full: AGENTS.md, `docs/agent/architecture.md`, glossary, the product pages, the evals and
judge-evaluation docs, every `src/harness-seed/judge/*.md` prompt, the facet-decomposition skill,
the check catalogue and two recipes, and the head of `checks.ts`, `skillopt.ts`, `scout.ts` and the
game template's CLAUDE.md. Not read: the renderer, the substrate internals, most of the 154 eval
scripts and the 455 conformance tests. Line counts below come from the repo tree, not from reading
every file.

Prompt text copied verbatim needs an MIT notice. Ideas and structures do not.

## 1. What Genex is

A macOS Electron app (about 431k lines across 2,222 files) that builds Three.js-only browser games.
It does not call models itself for the game code: it hosts Claude Code and Codex CLIs (or local
Ollama/Bonsai) as "contractors" and wraps them in a harness that plans, builds, looks at the
running game, judges it and iterates.

The product bet is the harness, not the model. The harness is TypeScript, shipped as a seed in
`src/harness-seed/`, copied into an editable workspace, and the in-app agent may edit its own
harness (with gates, snapshots and undo).

| Layer | What it is |
| --- | --- |
| Studio / substrate | Electron host: event store, snapshots, engines, sandbox (Seatbelt / srt-win), RPC the harness calls |
| Harness (`loop/`, 148 files) | Director, autopilot, facet loop, gauntlet, spike, scout, judge, evidence, checks, skillopt |
| Judges (`judge/`, 12 prompts) | Blind compare, facet compare, taste veto, liveness, playtester, vision check/batch, readability, code review, reference panel, optimization-preserve, artefact classes |
| Library | `checks.json` (5 technical checks) plus 45 craft recipes retrieved by failing check or named defect |
| Game template | Empty Three.js project with `window.__studio` contract the harness uses to inspect, step, seed and capture |
| Evals (`scripts/evals/`, 154 files) | Lanes x cases x reps, graders, append-only ledger, calibration |
| Genex Tools | Pay-per-generation asset service (Meshy, Blender, audio), wrapped as a plugin with a pinned CLI |

## 2. The ideas that matter

### 2.1 The game exposes a contract the harness can drive

`window.__studio` provides `seed(n)`, `step(dtMs)`, `pause()`, `state()`, named cameras, `hud`, and
a `demos` registry. The clock is owned by the harness, so a frozen replay and a capture see the same
frame. Rules in the template CLAUDE.md: tag every object, one probe per mechanic, time only from
`dt`, randomness only from a seeded rng, "what cannot be measured does not exist".

Everything else (checks, scoreboard, blind judging, regression credit) is built on this.

### 2.2 Checks are typed, mostly mechanical, and parsed rather than eval'd

Facets carry 4 to 10 checks: `scene` (over the three.js graph), `pixel` (`meanLuma in [0.32,0.45]`),
`probe` (`delta('player.x') > 0`), `demo`, `metric` (ratchets with tolerance), `vision` (a yes/no
over one crop) and at most one `play`. A small expression language is tokenised and parsed, never
`eval`'d. Failing checks get a reason string aimed at the builder.

The scoreboard is arithmetic: per iteration, check to pass/fail/unmeasured, compared mechanically
into flips, regressions, passing, failing. "Unmeasured" is a third state, never a pass.

### 2.3 Judges never score

- **Blind compare** picks A, B or tie on four facets (works, visuals, feel, play) with shuffled
  positions. Broken always loses. A clear feel regression keeps the old build even if the new one is
  prettier. No numeric score ("scores creep upward every round").
- The judge lists every distinct defect in the better build, worst first, with the camera that shows
  it; the builder receives the list verbatim.
- **Taste veto** can overrule the checks only by naming one regression and writing it as a new yes/no
  check. A veto without a named regression is void. It also names a `bigMove` (a structural
  transformation, never a tweak), `polish` nits kept out of `defects`, `satisfied` (strict: "when in
  doubt, false") and `scale` (`structural` or `polish`).
- **Liveness critic** scores eight principles 0 to 3 (extent, scales, purpose, life, next-step as
  "grow"; wear, light, material as "polish") and turns the worst grow gap into the next move.
- **Playtester** gets the real controls (screenshot, click, key, look), spends its full action
  budget, answers yes/no only for what it actually did, and names one `bigMove`.
- **Vision check** is one question over one crop, with confidence. Evidence rules: a failing vision
  check flips to pass only at confidence 0.7 or higher; a question hedged twice below 0.5 retires; an
  unanswered id is never a pass.
- Judges run as one-shot sessions with a cached rubric prefix and no builder history.

### 2.4 Plan, build, look, decide: the loop structure

1. **Scout** (read-only, computer use, 10 minute cap) opens the running game before planning, plays to
   the state the brief is about, returns a replayable setup script, the number of builders the ask
   deserves, files that matter, and what already exists. A failed scout is a missing report, not a
   failed run.
2. **Facet decomposition** produces typed facets with `owns` (disjoint files), `identity` checks,
   `milestones` (a ladder of 3 to 5 structural steps), `budgetShare`, and exactly one `mainOwner`
   allowed to edit the entry file. One facet is a valid answer; the origin of that rule was a run
   where six parallel facets edited one plaza and nothing merged.
3. **Facet loop** per round: build, review diff, gather evidence (load, prove the clock, drive,
   photograph, read), run checks, judge, decide. A round that only polishes while a milestone is
   open loses.
4. **Director** (a delegated session) conducts the whole night with tools: plan, goal_update,
   worker_start/status/steer/stop, judge, playtest, integrate, show, note, finish, look. It sleeps
   between wakes; the harness wakes it with a digest of what happened.
5. **Landing**: stop workers, sync head, fresh health pass, judge the landing, land only if the head
   moved and loaded or a judge passed that sha.
6. Verdict records `{pass, build, against, observed, measured, seen, decision, because}` and refs
   `refs/studio/runs/<runId>/...` make every decision auditable and every round resumable.

### 2.5 Learning, with gates

- **Ledger** per game (`library/games/<game>.jsonl`) plus derived lessons; the next night starts with
  the top five as "last time on this game".
- **Craft recipes** (45 JSON files) carry a check, an intent, a code sketch and win/loss stats. They
  are retrieved when a check fails or a judge names the matching defect, not stuffed on every board.
- **SkillOpt**: an analyst proposes at most 4 string-anchored edits to skill files; the edit is kept
  only if a blind pairwise gate on replayable sub-tasks mined from run transcripts says strictly
  better (tie rejects); rejected edits go into a buffer the next call sees. `SLOW_UPDATE` regions are
  never touched. Edits are staged with undo.
- **Self-edit gate**: the agent's code edits to its own harness are type-checked and boot-tested in a
  validation fork before landing. A wedged harness is rewound to the newest healthy snapshot.

### 2.6 Evals as a product discipline

Four lanes (Genex or raw CLI, Claude or Codex) with the same text, deadline, effort and
containment; one variable changes per comparison. Cases carry an exposure label (`none` or
`dev-tuned`), private holdouts, a control acceptance item no honest grader passes, and a static
anti-fitting check that fails CI if prompt text shares a 7-word shingle with a case brief. Graders
(prober, two-family checklist, pairwise judge) are trusted only behind a green calibration. The
ledger is local, append-only, closed-schema and metrics-only; only per-release exports are committed.
`judge-evaluation.md` specifies the fixed comparisons: valid page vs startup error, working input vs
disconnected handler, no-change with shuffled positions, prettier-but-broken, missing evidence vs
measured pass.

### 2.7 Engineering discipline worth noting

- Every loop fix gets one incident test that fails without the fix (`harness-incidents.test.ts`).
- Vocabularies are `as const` objects; behaviour is never decided by matching English text, only
  typed codes (`StopCode` beside `stoppedBecause`).
- One redactor, one table per vocabulary, hostile-input tables for every path/network boundary.
- Honest reporting rules baked into the product: a loaded page is not a successful build; worker
  finished, checks passed, integration and "Live shows it" are four separate facts.

## 3. What Genex does not have that Prosper does

- Multi-engine output (Phaser, Godot, Unity-style packs, service backends, Celaris), not only Three.js.
- Deterministic pipeline assembly of the integration layer (generated `systems.ts`, `main.ts`,
  scenes), with the model writing only glue. Genex lets the model write the game.
- Per-genre templates, add-on packs, licence-audited asset kits.
- A conductor with a DAG of units, per-unit gates, and an automatic repair agent (Jules).
- A key-pool swarm for 200 builds in parallel, and a training-data export for a 2B model.

Genex is a harness around expensive frontier agents on a user's own subscription. Prosper is a
pipeline around cheap, variable models, so its failure modes (invented imports, wrong entry point,
placeholder art) are ones Genex mostly never sees. That is why only the evaluation and judging layer
transfers cleanly.

## 4. Borrow list, ranked

Effort is a rough guess for a single focused pass.

| # | Borrow | Why it fits Prosper | Where it lands | Effort |
| --- | --- | --- | --- | --- |
| 1 | **Blind pairwise judge with shuffled positions, four facets, no scores** | The 2D benchmark and the Prosper-2B training set both need a quality signal that is not "build passed". Pairwise with `works` as an automatic loss is cheap and stable | New `benchmark/judge.py` over screenshots + state of two builds of the same spec; reuse the `blind-compare.md` structure (rewrite the text, do not copy) | M |
| 2 | **Verdict record schema + "unmeasured is not a pass"** | Prosper gates currently collapse to pass/fail; swarm triage would be faster with `observed / measured / decision / because` per unit | Add a `verdict` event kind in the conductor DB; surface in `state.json` | S |
| 3 | **Defect list handed verbatim to the builder** | Jules receives gate text today. A judge-produced, camera-tagged defect list for visual problems is the missing half | Feed `defects` into the repair prompt for the play-gate failures | S |
| 4 | **Playtester `bigMove` + "answer yes only for what you did"** | Gives the benchmark a real play signal and a ranked list of structural improvements per template | Extend the existing headless play gate with a model session limited to an action budget | M |
| 5 | **Vision check with confidence thresholds (0.7 flip, 0.5 retire, unanswered is not a pass)** | Our screenshot baselines are pixel diffs; yes/no questions over crops would catch "boxes instead of sprites" without hand-tuned thresholds | Replace part of the placeholder-art heuristics with one crop question per entity | M |
| 6 | **Liveness critic (extent, scales, purpose, life, next-step, wear, light, material)** | A ready-made rubric for the polish pass and for scoring 3D builds; the grow/polish split tells the repair agent whether to add or restyle | Add as an optional judge for the 3D family; adapt eight principles to 2D (drop `extent`, keep `life`, `next-step`, `feedback`) | S |
| 7 | **Scout before plan** | Prosper plans from the brief alone; a scout over the template's running seed would catch "the template boots into a different scene than the spec assumes" before units are built | Optional pre-decomposer step on edits and resumed projects, not fresh builds | M |
| 8 | **Milestone ladder per facet (3 to 5 structural steps, one per iteration)** | Directly addresses the repair loop polishing instead of adding missing mechanics; also gives the benchmark partial credit | Add `milestones` to the decomposer schema; judge "structural vs polish" on each repair round | M |
| 9 | **Eval ledger, lanes, exposure labels, holdouts, anti-fitting check** | The benchmark is the thing most likely to go wrong by tuning on its own cases. The 200 specs need a dev/holdout split now, before more fixes are tuned against them | `swarm/` ledger as append-only JSONL, `Docs/BENCHMARK-cases.md` with exposure per spec, a CI check against prompt/spec shingles | M |
| 10 | **Incident test per pipeline fix** | We already do this ad hoc (`test_swarm_gate_fixes.py`); make it a rule, one test that fails without the fix | Convention + short note in the repo guide | S |
| 11 | **SkillOpt-style gated edits for the decomposer/glue prompts** | Prompt edits are currently judged by eye over a few builds. A blind pairwise gate on replayed sub-tasks mined from past runs would stop regressions | Later; needs the benchmark first. Mine units from `events` | L |
| 12 | **Self-edit gate (typecheck + boot in a fork) and snapshots with health-by-boot** | Only relevant if we ever let an agent edit pipeline code or templates unattended | Defer | L |
| 13 | **Craft recipes retrieved by failing check or named defect** | Prosper's add-ons and skills are chosen by plan, not by failure. Retrieval-on-failure keeps prompts short for small models | Index `skills/` by gate failure id; inject only on matching repair rounds | M |
| 14 | **Director with wake loop** | Our conductor is a DAG scheduler; a director only pays off with expensive session-capable engines | Skip | n/a |
| 15 | **Own sandbox and pay-per-generation tools** | Different business model | Skip | n/a |

## 5. Suggested order

1. Items 2, 3, 10 this week; they are small and sharpen the swarm triage already running.
2. Item 9 before the next batch of fixes is tuned on the 200 swarm specs: split off a holdout of
   about 30 now.
3. Items 1 and 4 to make the 2D benchmark mean something beyond gate pass rates; then 5 and 8.
4. Items 11 and 13 once the benchmark gives a signal to optimise against.

## 6. Cautions

- Genex's judges assume frontier vision models. A 2B model, or a free-tier model, will not give
  stable A/B picks; calibrate against human labels first (their own `judge-evaluation.md` insists on
  this and on two independent reviewers).
- Their numbers (0.7 confidence, 4 edits, 5 lessons, 8 principles) are tuned for their models and
  genres. Treat them as starting points.
- Their claims about self-improvement are mechanisms, not measured results; the docs say a learning
  count does not certify a better game. Do not cite them as evidence that it works.
- Copying judge prompt text verbatim requires an MIT notice and a THIRD-PARTY entry.

## 7. Second pass: deeper findings

Read after the first report: `verdict.ts`, `facet/rules.ts`, `outage.ts`, `kinds.ts`, `ledger.ts`
(lessons), `review.ts`, `replan.ts`, the eval pairwise judge, the checklist vote, calibration
expectations, report statistics, comparability pins, and the prober's start-control, context-loss and
quick-rows modules. Status says what is wired into Prosper now (see `Docs/JUDGING.md`).

| Finding in Genex | Detail | Status in Prosper |
| --- | --- | --- |
| Pairwise in both orders | A pair is a win only if both orders agree; disagreement is `position-inconsistent`, an unparseable reply is `invalid` (never a tie); a one-sided typed no-build is a forfeit with no call | Wired: `judging/blind.py` |
| Votes across model families | Odd votes per family, fewer than 2 decided votes is inconclusive, families combine by conjunction and are never summed; a grader of the builder's own family is flagged | Wired: `critic.review` votes across providers; split never blocks |
| Calibration fixtures with asserted expectations | Empty canvas, placeholder, broken build, untouched template must fail; a known-good game must pass; a void grade is never green | Wired: `swarm/calibrate_judge.py` (calibrated on 5 of 5) |
| Strong flips vs self-agreement | A round is kept on mechanical flips unless a named regression vetoes; a check the judge wrote itself and then passed is not evidence (one night kept a worse car that way) | Design rule: the judge may only fail a build, never rescue one the mechanical gate failed. Holds in `gate` mode |
| Provenance and revision pins | Prompt sha, run pins and the exact tree revision are recorded; comparing runs with different pins is refused; acceptance is per revision | Wired for reviews: `prompt_sha`, `commit`, `tree` |
| Lessons derived without a model | The ledger is bucketed into sentences ("kept 3 of 4 on this seam"), top five go in the next brief as "last time" | Wired: `judging/lessons.py` into builder prompts |
| Same inputs per kind | Eight kinds each carry a play script, so two builds are compared on identical controls | Wired: `frames.FAMILY_SCRIPTS` |
| Learn only from builds that really work | Crystallizing, recipes and statistics are gated by evidence | Wired: broken reviews are not crystallized and lower the template score |
| Unreachable or unsure judge is no verdict | "An answer it was not surer of than a coin flip counts as none"; a provider outage is "weather, not a verdict" and is waited out with backoff (1, 2, 5, 10, 15 minutes), while usage caps and auth errors are never retried | Wired: unmeasured is never a pass or fail; `conductor/outage.py` waits out provider weather (60, 120, 300, 600, 900 s) outside the regen budget and never retries a usage cap or bad key |
| Same failure reason four times means change the plan | Repeated identical failure opens a replan (`repoint`, `relax` or `drop`); two replans per check, then it stays | Wired: `conductor/escalation.py` moves a unit to the next provider on a ladder (`PROSPER_ESCALATION_PROVIDERS`) after the same failure signature repeats |
| Diff review with a `gaming` flag | A cheap mechanical scan of the diff, then a model pass, flags a check made to pass without the work (a forced probe or flag) | Wired (mechanical pass only): `conductor/repair_review.py`; a green gate with a gaming diff becomes `repair-gaming` |
| Round headroom | A round starts only if the time left covers 1.25x this worker's own average round | Wired: `conductor/headroom.py` in the Jules round loop |
| Done means the identity checks pass and the judge says satisfied | Judge-grown checks steer but never block finishing, so a worker can stop | Not wired; informs how Jules decides to stop |
| Milestone ladder | Each facet carries 3 to 5 ordered structural steps, each one round's work; polish alone loses | Wired as a post-gate climb, not in the decomposer: `conductor/milestones.py`, `PROSPER_MILESTONES=0` turns it off, rungs that break the gate or game it are put back |
| Scout before planning | A read-only session plays the build to the requested state and sets the builder count | Wired: `judging/scout.py` feeds Jules' brief (Prosper builds from scratch, so repair is where an existing build exists) |
| Deterministic style distance | Six-part distance (luma, hue, palette, saturation, contrast, row profile) to reference stills, 0 to 1 | Wired: `judging/style.py`; a `reference.png` beside a project's units adds `style_distance` to its review |
| Prober hygiene | Rows fail only on positive evidence and say `unknown` otherwise; a WebGL context loss counts only if the render loop did not carry on; start-control is found by geometry (topmost hit at its centre), not by label text | Principle adopted in the judge; the others apply to `verify-play.cjs` |
| Report statistics | Wilson intervals for pass rates, exact zero-failure bound, Mantel-Haenszel pooling across cases, Holm for primaries, Bradley-Terry for pairwise strength, bootstrap only at n >= 8 | Wilson wired: `conductor/stats.py`, `swarm/report.py`. Mantel-Haenszel, Holm, Bradley-Terry and bootstrap are not |
| Incident tests | Every loop fix gets one test that fails without the fix | Already practised (`tests/test_swarm_gate_fixes.py`) |

### What the first reviews showed

Reviewing the swarm's finished builds with the judge (ledger `/workspace/swarm/ledger/reviews.jsonl`)
found builds that pass every gate yet are not working games: the first build, "Fox Wall-Jump
Climber", shows a red "glue.ts missing" on screen, a clipped player and placeholder shapes. The
gate pass count therefore overstates quality. See the swarm report for the measured share.
