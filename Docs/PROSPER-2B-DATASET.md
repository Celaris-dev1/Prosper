# Prosper-2B training data

`artifacts/prosper-backend/scripts/export_training_set.py` turns every build the pipeline has run into fine-tuning data.

```
python scripts/export_training_set.py --workspace /workspace --out /workspace/training [--json] [--only-quality good] [--no-units]
```

Re-run it whenever builds finish; it rebuilds the whole set from the conductor DB and the project folders, so it is safe to repeat.

## What it reads
- conductor DB: projects (spec), units (unit spec, state, patch rounds, vision score), events (play-gate verdicts, build failures)
- `projects/<id>/units/<unit>/`: the files each approved unit shipped (text files under 60 KB; vendored and pipeline-owned files skipped)
- `projects/<id>/repairs.jsonl`: every Jules round: failure before, files changed, unified diff, verdict after, model, minutes
- `projects/<id>/regen-evidence.json` and `data/jules_fixes.jsonl`

## Sources (`meta.source`, pick with `--sources`)
| Source | Records | Written by |
|---|---|---|
| `pipeline_build` | unit builds, gate failures with reasons, Jules repairs, build outcomes | third-party models through the pipeline, plus Jules |
| `seed_pack` | `seed_part`: a template description and one part -> that part's files (data/skills/templates, 136 packs) | written in this repo |
| `git_history` | `git_fix`: description of a pipeline problem -> the code diff that fixed it (fix commits, small diffs) | written in this repo |

Latest export (2026-10-04): 483 records, about 1.4 M tokens: 167 pipeline_build, 238 seed_pack, 78 git_history. Quality: 408 good, 69 failed, 6 incomplete.

## What it writes (`--out`)
| File | Content |
|---|---|
| `prosper-2b.jsonl` | one chat-format record per line: `messages` (system, user, assistant) and `meta` |
| `prosper-2b.train.jsonl` / `.val.jsonl` | split by project (95/5), so no build leaks across the split |
| `prosper-2b.json` | same records as one JSON array (`--json`) |
| `manifest.json` | counts by type, quality, outcome, platform; token estimate; redaction count |

## Record types (`meta.type`)
- `unit_build`: game spec + unit spec -> the files the unit shipped
- `gate_failure`: gate verdict + error text -> first error, what fixed it (or that the regen loop rebuilt the unit)
- `repair`: failure before -> Jules' diff. `meta.outcome` is `fixed` or `not_fixed`; failed repairs are kept as negatives
- `seed_part`: template description + one part -> that part's files
- `git_fix`: pipeline problem description -> the code diff
- `build_outcome`: spec -> final result, gates failed on the way, regens, Jules rounds, whether the bundle holds the real game

## Quality labels (`meta.quality`)
`good`: passed the play gate and the bundle holds the genre units. `suspect`: passed, but the bundle looks like one unit's demo (the Racer false positive). `failed`: failed a gate. `incomplete`: never reached the play gate. Filter with `--only-quality good` for a clean positive set; keep `failed` for contrastive or preference training.

## Secrets
Every value in the backend `.env`/`.env3` and `/tmp/prosper_secret`, plus token-shaped strings (nvapi-, sk-, mstrl_, ghp_, AKIA, AIza, xox*, Bearer, PEM private keys), become `<REDACTED>`. The count is in the manifest. Read a sample before sharing the file.

## Read this before training
1. **Size.** 483 records, about 1.4 M tokens, from 11 builds plus the repo's own seeds and fix commits. That is seed data for a style or format pass. A 2B model needs hundreds of finished builds to learn the pipeline's repair behaviour. Keep running builds and re-export.
2. **Provider terms.** The `seed_pack` and `git_history` records were written with Claude's help, and Anthropic's terms restrict training competing models on Claude output too; check them before using those sources.
   For `pipeline_build`: The assistant side of these records is output from third-party models (NVIDIA-hosted GLM, hcn Kimi, Mistral, DeepSeek and the Jules agent's model). Several providers forbid using their output to train a competing model. Check each one's terms before training; `meta.model` is set on repair records, and unit builds can be filtered by the usage log at `llm_usage.jsonl`.
3. **Game code.** Generated games use CC0 asset kits (Kenney) and Poly Haven CC0 models; credits are in each project's `ATTRIBUTIONS.md`.


## Donations from users (opt-in)
Settings → "Share my builds" lets a user agree, download their own data as `prosper-my-builds.json`, donate it, or withdraw.
- **Code:** `core/training_export.py` (`user_records`) builds the records from the user's own pipeline builds only (never the seed packs or fix commits), keeps `good` and `failed` builds, and removes provider keys (environment and custom providers), token-shaped strings, emails, home folders and IP addresses. `scripts/export_training_set.py` is the same operator tool as before.
- **Consent:** off by default, stored on the user's machine, versioned (`CONSENT_VERSION` in `core/data_sharing.py`): changing the wording asks everyone again.
- **Receiving side (the activation service):** set `PROSPER_DONATIONS_DIR` to a private folder. `POST /donate` needs a valid, active licence token, re-scrubs on arrival, limits a donation to 25 MB and one per licence per hour (counted in memory only), and checks the licence and then forgets it: the donation is stored as `<dir>/<random receipt>.jsonl` with nothing that identifies the donor. The donor's copy of Prosper keeps the receipt. `POST /donate/withdraw {receipts:[...]}` deletes those files. A user who loses the receipt cannot withdraw (we cannot find their donation), and the privacy text says so. Without `PROSPER_DONATIONS_DIR` the endpoints answer 404 and donating is off.
- **Policy shown to users:** models trained with donated builds are free for Prosper users only. Say nothing more specific than that until a model exists.
- **Before training on donations:** the records contain text written by third-party AI providers (see "Read this before training"), and the donor is told to share only if their providers allow it. Keep `meta.model` where it exists and do not train on records you cannot trace to a provider whose terms allow it.
