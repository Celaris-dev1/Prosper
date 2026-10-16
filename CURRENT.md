# CURRENT

Running log. After each finished piece of work, add a line here (newest first) and commit it with the work.

## 2026-10-16
- Rebuilt the v2 training set: 3,885 train / 172 val rows, 1,331 integration rows, 11 held-out games kept out of train.
  `scripts/intsynth_build.py` now accepts rows with no stored context (River `out/c`, Haiku game rows) and reads `game_*.jsonl`.
  Manifest: `artifacts/prosper-backend/swarm/train_v2_manifest.json`.

## Open
- Release build: the three compiled files (Windows, Mac, Linux) were not found in the repo or in GitHub releases. Waiting on the owner to say where they are (CircleCI?).
- Website: "download first, pay at activation" (`PLAN.md` section 15). Not started. Unactivated-build behaviour undecided.
- TPU training preflight still failing (`kaggle_work/kernel_tpu/train_tpu.py`), so v2 is not trained yet.
- `packs` GitHub workflow fails on every push. Not investigated.
- Owner actions: rotate the credentials found in the v5.5 zip `.env`; delete the CircleCI token; reset the Vyce root password.
