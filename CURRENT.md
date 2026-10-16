# CURRENT

Running log. After each finished piece of work, add a line here (newest first) and commit it with the work.

## 2026-10-16
- Site (`Celaris-dev1.github.io`, branch `claude/prosper-repo-review-hpn2d2`, not live until merged to main): download-first. Nav, hero, pricing and final CTA now say Download Prosper; Buy a license is secondary; new Prosper card on `/download/`. Its links point at the GitHub release page `v0.1.0` until the build files are attached.
- Started CircleCI pipeline #44 (branch `claude/prosper-repo-review-hpn2d2`, version 0.1.0): Linux, Windows and Mac release builds running. Template key env var is set. Next: download the 3 artifacts, attach them to a GitHub release. (CircleCI token: owner holds it, it is not stored in the repo.)
- Rebuilt the v2 training set: 3,885 train / 172 val rows, 1,331 integration rows, 11 held-out games kept out of train.
  `scripts/intsynth_build.py` now accepts rows with no stored context (River `out/c`, Haiku game rows) and reads `game_*.jsonl`.
  Manifest: `artifacts/prosper-backend/swarm/train_v2_manifest.json`.

## Open
- Release build: pipeline #44 running; no earlier release build had ever run on CircleCI.
- Website: download-first done on a branch; needs merge to main to go live, exact file links after the release, and the unactivated-build rule (undecided). In-app activation screen link to checkout not done.
- TPU training preflight still failing (`kaggle_work/kernel_tpu/train_tpu.py`), so v2 is not trained yet.
- `packs` GitHub workflow fails on every push. Not investigated.
- Owner actions: rotate the credentials found in the v5.5 zip `.env`; delete the CircleCI token; reset the Vyce root password.
