# Judging layer

Code: `artifacts/prosper-backend/conductor/judging/`. Design source: `Docs/GENEX-ANALYSIS.md`.

The play gate answers "does it boot and reach a gameplay scene". The judging layer answers "does it
look and play like a game": it drives the built game like a player, photographs it, and has a vision
model review the pictures.

## Pieces

| Module | Job |
| --- | --- |
| `frames.py` | Serves a built tree, drives it with `scripts/capture-frames.cjs` (click through the title, press start keys, play a short burst, move the pointer) and returns up to four frames plus console and page errors and scene state. Never raises. |
| `vision.py` | One vision call over the OpenAI-protocol providers in `~/.prosper/providers.json` (default `nara-1` and `modelrouter-1`, two model families that vote; override with `PROSPER_JUDGE_PROVIDERS`). Returns `None` when nothing answered. |
| `critic.py` | Reviews one build: `works` true/false, every distinct defect worst first with the frame that shows it, up to three polish nits, and eight principles (readable, state, affordance, feedback, depth, composition, palette, finish) scored 0-3 only to name the biggest gap. |
| `blind.py` | Compares two builds of the same spec. A/B is shuffled on every call. Facets: works, visuals, feel, play. No scores. Broken loses; a clear feel regression keeps the incumbent; otherwise visuals decide. |
| `vision_check.py` | One yes/no over one picture with confidence. A failing check flips to pass only at 0.7 or more; two answers under 0.5 retire the question; no answer is never a pass. |
| `gate.py` | The hook in `ConductorService._verify_browser_playable`. |

## Rules the layer follows (from Genex's evals)

- **Both orders.** `blind.compare` judges every pair twice with A/B swapped. A facet is decided only
  when the two agree; a disagreement on works or visuals is `position_inconsistent`, never a tie. A
  side that shipped no build forfeits to the other without a model call.
- **Families vote.** `critic.review` asks each provider in `vision.families()` once. `works` is True or
  False only when every answering family agrees; a split is `None` and never blocks a build ("the
  judges could not tell" is a fact about the instrument, not a defect of the game).
- **Unmeasured is not a pass.** No frames, no usable answer, or a provider outage is `measured=False`.
- **Calibrate before trusting.** `swarm/calibrate_judge.py` builds an empty canvas, an error string, a
  thrown exception, a TODO page and one known-good game, and exits 0 only if the judge fails the four
  and passes the one. Rows go to `ledger/calibration.jsonl` with the prompt hash and pipeline commit;
  re-run after any prompt or provider change.
- **Provenance.** Every review records `prompt_sha`, the pipeline `commit`, the `tree` hash it saw and
  each provider's vote, so rows from different revisions are never compared as if equal.
- **Same inputs per kind.** `frames.FAMILY_SCRIPTS` gives every build of a family the same play script.

## Where the reviews are used

- Verdict: `verdict["judge"]` and a `quality.review` event (advisory), or a failed gate (`gate` mode).
- Crystallizer: a build the reviewer says is broken is not learned from; `build_skills.score_build`
  subtracts 5 for a broken review and 0.25 per listed defect (max 1.5), so a broken build can no
  longer be the canonical template of its slot.
- Builder prompts: `judging/lessons.py` derives "LAST TIME ON THIS KIND OF GAME" lines from the review
  ledger (a defect bucket seen in at least two builds of the family; deterministic, no model).
  `PROSPER_JUDGE_LESSONS=0` switches it off. Note it changes prompts, so it is a pin when comparing runs.

## Modes (`PROSPER_JUDGE_MODE`)

- `off`: nothing runs.
- `advisory` (default): after a `playable` verdict, capture and review; the record goes on the verdict
  (`verdict["judge"]`) and into a `quality.review` event. The verdict never changes.
- `gate`: a review that measured the build and found it broken turns the verdict into `game-error`
  with the defects as `detail` and `transcript`, so quick fix, Jules and unit regeneration receive
  them verbatim, and their re-gate includes the judge. An unmeasured review never fails a build.

Stay in `advisory` until the judge's answers have been checked against people (two reviewers, A/B
shuffled, a confusion table). Do not turn on `gate` for a swarm run before that.

## Benchmark tooling (`artifacts/prosper-backend/swarm/`)

- `judge_builds.py`: review every finished build, appending one row each to
  `/workspace/swarm/ledger/reviews.jsonl`.
- `bench_pairwise.py FIRST SECOND [--family F]`: blind pairwise comparison (both orders, repeated);
  the row records whether the repeats agree. `/workspace/swarm/ledger/pairwise.jsonl`.
- `calibrate_judge.py`: the calibration above.
- `holdout.py`: reserves 30 unbuilt specs, stratified by family and size, in
  `/workspace/swarm/holdout.json`; labels every spec `dev`, `dev-tuned` or `holdout` in
  `exposure.json`. `scripts/swarm_run.py` skips holdout specs unless `--only-holdout`.
  A failure on a holdout spec is reported, never traced into a fix; reproduce it on a dev spec first.

Ledgers are append-only JSONL with metrics and defect text only.

## Known limits

- Vision providers on free tiers vary in quality and rate limits; every judgement is a sample.
  `bench_pairwise.py --repeat` exists to expose position bias.
- Capture drives generic controls. Games that need a specific input to start may be photographed
  on their title screen; the critic then reports what it saw, not that the game is broken.
- Frames come from the same headless Chromium as the play gate (software GL).
