# CURRENT

Running log. After each finished piece of work, add a line here (newest first) and commit it with the work.

## 2026-10-16
- Licence key ROTATED (owner could not copy the old key off the Vyce box). New public key committed (`core/license_public_key.pem`, DER sha256 prefix `068216332a878efb`); a Worker-signed token verifies against it. Old key `9f5f0d419b32963c` is retired, keep it on the box. Release rebuild started: CircleCI pipeline #54 (Linux/Windows/Mac). The earlier #44 zips contain the OLD key: do not ship them. New private key was shown once in chat; it goes only into Cloudflare secret `LICENSE_PRIVATE_KEY` (treat as exposed; rotate later if wanted).
- Worker secrets list given to owner (bank details = Lead account, new PINs only, no import). Gmail app password for proluog@gmail.com was shared in chat: it goes ONLY into the Cloudflare secret `GMAIL_APP_PASSWORD`, never into this repo. Licence key: keep the existing one (fingerprint `9f5f0d419b32963c`); a new key would break the 3 built releases. Open: owner sets secrets + deploys, `prosper.qzz.io` custom domain, bank alert sender address (grey.co assumed, account is at Lead).
- New `deploy/cloudflare-worker/`: licensing backend ported from Apps Script to a Cloudflare Worker (Durable Object SQLite, cron every minute reads Gmail IMAP for bank alerts, SMTP sends PINs, Paystack, activate/verify/deactivate, buy page, admin routes). 3 tests pass (`npm test`, Node 22). NOT deployed. Needs secrets: LICENSE_PRIVATE_KEY, ADMIN_SECRET, GMAIL_USER, GMAIL_APP_PASSWORD, bank details. Default plan $25/mo (site price); old Apps Script tiers $49-$1999 differ, owner to decide. IMAP/SMTP against real Gmail untested.
- New `deploy/vps/caddy_setup.sh`: for the Vyce VPS (it runs Caddy, no nginx, no prosper-activation service). Installs backend (buy page, port 8000) + activation (8100) as systemd services behind Caddy; refuses to run without the EXISTING signing key (`PRIVATE_KEY_FILE=`) and checks it matches `core/license_public_key.pem`. `NEW_KEY=1` makes a new key (breaks all issued licences + built releases). Syntax-checked and key-check logic tested; NOT run on the box.
- CircleCI pipeline #44 finished: Linux, Windows, Mac release builds all passed. Zips downloaded and checksums match (`prosper-0.1.0-{linux-x86_64,win32-amd64,darwin-arm64}-cp312.zip`, 276/118/121 MB). No `.env`, private key or database inside; only the public licence key. Not yet attached to a GitHub release (no release tool here): owner downloads from the CircleCI job Artifacts tab (jobs 10, 11, 12) or uploads.
- `prosper.qzz.io/buy` returns Cloudflare 522 (origin down). Fix on the VPS: `systemctl status prosper-activation nginx` (script: `deploy/vps/vps_setup.sh`). Not checked: I have no access to the box.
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
