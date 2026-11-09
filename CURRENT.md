# CURRENT

Running log. After each finished piece of work, add a line here (newest first) and commit it with the work.

## 2026-11-09
- 3D looks on DeepSeek/GLM: research and a small experiment in `Docs/3D-VISUALS-RESEARCH.md` (frames `Docs/benchmark-assets/3d-art-card-ab.jpg`). The three.js contract's one look line ("emissive materials with bloom ...") is replaced by an art-direction card (`conductor/look3d/art_card.md`: forms, world, materials, light, effects, HUD, camera); `PROSPER_ART_CARD=0` puts the old line back. In single-call tests on River (DeepSeek-V4.1-Flash, GLM-5.3-Flash; 3 cells per arm, one sample each, not blind) the card gave the best frame every time and the old line gave a burnt-out bloom once and a blank page once. A runtime-starter arm (model writes on `runtime/` + kit) LOST every time: `dusk` too dark, `day` pale, ground edge visible, API misuse. NOT run: the full pipeline with the card (next step: h2h 3D briefs with the flag off and on). OpenGame on DeepSeek via River: needs `reasoning:false` in `.qwen/settings.json`, then copied a 2D Phaser template and stopped without writing a game. Harness: `scripts/art3d_ab/` (keys from `RIVER_KEYS`). River keys were pasted in chat: not in the repo; owner should rotate them.
- three.js is now the default 3D engine, and the three.js templates are used by default. Before this, a 3D request with no engine named went to Godot (`platform_routing`, and the API default `godot+gdscript`), and template-first was off unless `PROSPER_TEMPLATE_FIRST=1`, so none of the 46 gated three.js seeds was reached with default settings. Now: `PROSPER_3D_ENGINE` defaults to `threejs` (`godot` flips it back; a request that names Godot still gets Godot); an empty platform is routed by dimension instead of becoming Godot; `template_build` is on for three.js seeds (Phaser seeds still need `PROSPER_TEMPLATE_FIRST=1` or a user template; `=0` turns all of it off) and picks the engine itself, so a brief with no engine whose genre is a 3D-only seed ("curling", "bowling") builds from that seed unless it says 2D. Tests: `tests/test_platform_routing.py`, `tests/test_template_build.py`, `tests/test_user_packs.py` (38 pass). NOT changed: `mcp_server.py` still defaults to `godot+gdscript`. NOT run: a full pipeline build. `tests/test_threejs_dungeon_logic.py` errors here before and after the change (esbuild cannot resolve `three`: npm package not installed in this container).

## 2026-10-17
- Site /Docs page merged to main (PR #2): guide, FAQ, changelog, v0.1.0 'functional, not polished' notice, 'unactivated build does nothing', support = prosper@omucloud.co (also in PIN emails + Docs/USER-GUIDE.md). OPEN: legal drafts in `Docs/*-draft.md` still contain [brackets]/[CONFIRM], Stripe and tier names (Solo/Team/...), and a wrong support address (omumail.co); NOT published: footer Terms/Privacy still link to Prolu's. Owner says legal is reviewed: need the final text. Launch promo (first 100 members 2 months free, Discord week) is promised on the site but NOT implemented in the Worker (`/launch/info` returns cap 0). Pricing section exists on the home page; FAQ added to /Docs. Waiting on CircleCI #62 to host release zips at prosper.qzz.io/dl/.
- New `Docs/USER-GUIDE.md` (start, activate, AI key, build via UI and Conductor API, stages, time by key type, reliability from BENCHMARK-launch, troubleshooting). Per-model accuracy figures the owner quoted (DeepSeek-V4.1 22%, Haiku 98%) are NOT in any repo benchmark, so they are left out until their source run is known. NOTE: the data-donation feature posts to the activation service, which the Worker does not implement yet (task #30). `Docs/INSTALL.md` still says Linux tested on 3.11; builds need 3.12.
- Site MERGED to `main` (PR #1 on Celaris-dev1.github.io, merge f0f8f27): download-first CTAs, buy link to prosper.qzz.io/buy, only Void Runner playable. GitHub Pages rebuilds in a minute or two; owner to check prolu.indevs.in. Still open: text-up / void-space tightening in the games section; release download links point at the GitHub release page until the new zips are hosted.
- Buy page restyled to match the main site (black, Zalando Sans / Newsreader / Geist Mono, blue buttons, copy buttons, total shown); added `/launch/info` (the site asks for it). Paystack TEST key set on the box (`PAYSTACK_SECRET_KEY`, value not in git): card order creates a Paystack checkout URL. FIXED a Workers bug (`this.fetch` illegal invocation) that broke card pricing, and a bad edit that dropped the mailer for ~10 min (box redeployed, PIN + owner emails verified in Gmail). Edge worker code in `deploy/cloudflare-edge/index.js` now passes the app's own JSON 503s through; the dashboard copy must be re-pasted. The LIVE Paystack key was pasted in chat: NOT installed; owner should roll it in Paystack (it is exposed) before going live. Test card payment end-to-end not done yet (needs the Paystack checkout page).
- `https://prosper.qzz.io` is LIVE: Cloudflare Worker `prosper-edge` (made by hand in the dashboard from the code in `deploy/cloudflare-edge/index.js`, variable `BOX_URL`) proxies to the instabox box; `/health`, `/info`, `/buy` all 200 from outside. Owner still has to confirm the cron trigger `*/15 * * * *` is saved on that Worker (it keeps the box awake; box pauses after 30 min idle). `PUBLIC_ORIGIN=https://prosper.qzz.io` is set on the box. Open: bank alert sender address (Lead) for auto-matching; price decision; site merge + Buy link to `https://prosper.qzz.io/buy`; set `PROSPER_ACTIVATION_SERVER_URL=https://prosper.qzz.io` in releases/docs; rebuild releases (installer Python fix); rotate instabox key, CircleCI token, Gmail app password.

## 2026-10-16
- MAIN licensing server now runs on the instabox machine `prosper-test` (id `m_agqunfym4yblbittspn6upofqa`): the Worker code from `deploy/cloudflare-worker` under workerd (`wrangler dev`, systemd units `prosper-lic` + `prosper-lic-poll.timer` every minute), code and state in `/data/home/licensing`, settings in `/data/home/licensing/.dev.vars` (chmod 600; NOT in git). Public URL `https://3000-agqunfym4yblbittspn6upofqa.instabox.tech`. Tested on the box: order, owner confirm, PIN email, activate, verify, Gmail IMAP+SMTP login all ok. Secret NAMES set there: LICENSE_PRIVATE_KEY (NEW key, public half in repo), ADMIN_SECRET, GMAIL_USER, GMAIL_APP_PASSWORD, OWNER_EMAIL, BANK_ACCOUNT_HOLDER/NUMBER/TYPE, BANK_ROUTING, BANK_NAME, BANK_ALERT_SENDERS (guess `lead.bank,grey.co`). Values are never written to the repo; if the box is lost they must be re-supplied by the owner. TODO: deploy `deploy/cloudflare-edge` (proxy for prosper.qzz.io + 15-min ping), then set PUBLIC_ORIGIN on the box and copy updated `src` there (`PUBLIC_ORIGIN` change is only in git so far).
- Fresh-install test on an instabox box (`prosper-test`, 4 vCPU/8 GB, Debian, Python 3.13): pipeline #54 Linux zip downloaded, sha256 matches, unzipped, `scripts/linux/install.sh` ok, Prosper started under Python 3.12 and `/health` = 200 (`/` redirects to setup). FOUND: the installer picked Python 3.13 first but the build is cp312-only, so `prosper` refused to start; fixed `scripts/linux/install.sh` to require the build's Python (BUILD.json) with a clear message. Fix is NOT in the #54 zips: rebuild before shipping. Box auto-suspends after 30 min idle (setting would not change via API); instabox API key was shared in chat, owner should rotate it. Windows/Mac zips untested.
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

## 2026-10-17 launch offer + legal
- Worker: `/launch/info`, `POST /launch/claim` (env LAUNCH_CODE, LAUNCH_CAP=100, LAUNCH_DAYS=60). One claim per email; PIN valid 60 days from claim; closes after 100. Tests: 4 pass. Deployed to the box; values live in the box's .dev.vars (code name: LAUNCH_CODE).
- Buy page shows a "Launch offer" claim form when the code is set.
- Site: new /legal/ page (terms, privacy, refunds + launch offer); footer Terms/Privacy now point to it. Download buttons point at prosper.qzz.io/dl.
- Legal drafts in Docs/: support address fixed to omucloud.co; the site /legal/ text is the current version. Refund rule I chose (7 days if not activated) needs owner OK.

## 2026-10-17 live test
- Launch claim via prosper.qzz.io worked (test email +test1, so 99 of 100 left). Linux #62 build installed fresh on the box (Python 3.12) and `prosper activate` with the claimed PIN returned "Activated. Plan: pro".
- Found: box was SUSPENDED (not just paused) and the edge only retried; I had to POST /machines/<id>/start on the instabox API. Edge cron ping did not keep it awake.

## 2026-10-17 licensing moved to Cloudflare Workers
- Worker `prosper-licensing` (DO `Ledger`, cron every minute) deployed to the user's Cloudflare account; custom domain prosper.qzz.io now points at it (old edge worker `yellow-mountain-aeb7` is detached, can be deleted). State is fresh (the box's old records were test-only).
- Secrets set via `wrangler secret bulk` from the box's .dev.vars, plus INSTABOX_KEY and var INSTABOX_MACHINE. Vars: FILES_URL (box port 3001, now published), BANK_ALERT_SENDERS=lead.bank,grey.co.
- `/dl/*` proxies to the box; if the box is down it POSTs instabox /start and retries (tested: suspended box, download started in ~6s).
- Verified on the live domain: launch claim, bank order, Paystack test checkout URL, real client activation ("Activated. Plan: pro").
- TODO: owner should revoke the Cloudflare API token and rotate the instabox key afterwards; both were pasted in chat.

## 2026-10-17 2B retrain started
- Dataset: previous Kaggle set (2406 train / 107 val) + 174 new clean records from a fresh export (restricted-provider outputs already filtered by the exporter). Val set unchanged so the new run compares to the old (eval_loss 0.435).
- Kaggle kernel prospernwo/prosper-lora-train-2b pushed as version 4 (Qwen3.5-2B-Base, LoRA r64, T4). Last run took ~430 min; budget 10.5 h. Fetch with `train_on_kaggle.py fetch --target 2b --out <dir>`.

## 2026-10-18 2B retrain on the v2 set (3885 train / 172 val)
- The earlier retrain (kernel v4) used the old 2.5k "all" set. The real latest set is /workspace/training/v2 (build_train_v2.py: old good + swarm worker builds + integration + picks). Added a `v2` dataset to train_on_kaggle.py and pushed kernel version 5 with `--dataset v2 --epochs 2` (Kaggle dataset prospernwo/prosper-train-v2 refreshed).
- Kernel v4 may still be running in parallel on the old set: stop it in the Kaggle UI to save GPU quota.
- Fetch: `train_on_kaggle.py fetch --target 2b --dataset v2 --out <dir>`.
- 2026-10-18: killed v4 by deleting kernel prosper-lora-train-2b (Kaggle CLI has no cancel); re-pushed as version 1 on the v2 set (2 epochs). Kaggle API quota readout: GPU used 31202 s vs "totalTimeAllowed" 21600 s, refresh 2026-10-24: watch whether the run is cut off.

## 2026-10-18 graphics plan
- Wrote Docs/GRAPHICS-PLAN.md: baseline facts (8/10 pass gate but 5/10 look clean), open-source competitors (OpenGame, game-exa, threejs-game-skills), techniques (three.js Look.js exists; Phaser has no equivalent; Phaser 3.60 FX), asset-model licences (to verify), 7-phase roadmap with acceptance tests and rollbacks, open decisions.
- Nothing visual was changed. Decisions needed from owner: freeze baseline before launch; 2D first; preset count; asset generation in scope.

## 2026-10-18 graphics branch (graphics/look-v1)
- Phase 0/4 tools: scripts/visual_stage.py (stage seeds with pipeline scripts), scripts/visual_capture.cjs (modes: on = new, base = fx off, off = no look), scripts/visual_score.py (pixel stats: entropy, edge, contrast, colourfulness, richness; --compare baseline.json).
- Phase 1 first cut in core/web_templates/prosper-look2d.js: glow on pickups, drop shadow on hero/enemies, spark burst on collect, camera shake + flash when a HUD "lives/hp" number drops. Off with window.PROSPER_FX=false or ?fx=0. 3 seeds: richness play 58.2 -> 60.6, no new console errors.
- Not done yet: phase 2 (3D look-kit), 3 (style presets), 5 (asset gap-fill), 6 (WebGPU). Full 2D seed baseline not yet frozen.

## 2026-10-18 2B retrain attempt 1 failed, attempt 2 launched
- Attempt 1 (two T4, DDP): trained to ~step 330/798, then a hang; torch killed it after the 2h ddp timeout (rank 0 exit -9). Single-GPU fallback restarted from 0 and ran out of GPU memory. Checkpoint-300 saved locally (no eval).
- train_on_kaggle.py launcher now: ddp_timeout 900s, two DDP attempts that resume from the last checkpoint, then one-GPU runs with window 4096/2048/1536, resuming. Could not smoke-test locally (no torch here); syntax checked only.
- Attempt 2 pushed as kernel version 2 (status QUEUED at push). Check: train_on_kaggle.py status --target 2b; when COMPLETE fetch and read report.json "gpus" and eval loss vs 0.435.

## 2026-10-18 phase 2 (3D look) first cut
- runtime/Look.js (pack + 24 seed copies): 2048 shadow map on desktop (1024 on mobile), normalBias/radius against acne, plus a dim shadowless fill light tinted with the look's sky colour.
- 4 small 3D seeds, before vs after: richness 80.6-81.0 vs 80.6 (no real change in pixel stats; side-by-side shows only a slight difference). No blank frames, no new errors. test_look3d passes. Full test suite not run (23 collection errors from missing deps in this container).

## 2026-10-18 presets + status
- Added `noir` and `pastel` looks (2D look layer incl. per-theme saturation, 3D Look.js + look-boost, template_build THEMES, brief words in look3d). Rendered on the platformer seed: noir grayscale, pastel soft; 11 tests pass.
- GRAPHICS-PLAN.md section 8 lists what landed and what did not (phase 5 and 6 not done).
- Full 2D baseline capture still running (/home/user/gfx/runall); score it with visual_score.py when done.

## 2026-10-18 2D baseline frozen
- Docs/BASELINE-graphics-2d.json: 20 Phaser seeds x 3 modes. Richness (play): look + fx 67.5, look only 67.4, no look 64.7. Title screens 56.2 / 56.1 / 53.7. No blank frames, no new console errors.
- Reading: the existing look layer adds about 2.7 points; my juice effects add about 0.1 (they are small and do not move pixel statistics). Pixel richness is a crude measure; it is not a play-gate or human-looks result.

## 2026-10-18 benchmark summary + landing v2
- Docs/benchmark-assets/BENCHMARK-summary.png (and .html source): one-table head-to-head, columns Claude Code / Prosper raw / Prosper with templates / OpenGame / OhMyGame; rows model, games made, playable, time, tokens, visuals, repair rounds. Numbers copied from BENCHMARK-launch.md section 5; "not recorded" where we have no figure. Not a blind or like-for-like comparison.
- Landing v2 built on site repo branch landing-v2 (not live). It has no "Open source" tag; the live site still has it until landing-v2 (or a small fix) is merged to main.

## 2026-10-18 launch code live and verified end to end
- The shared launch code from the owner is now the Worker secret LAUNCH_CODE (set with wrangler using the owner's pasted API token; the token is NOT stored anywhere). Before this the Worker had a different code and rejected the owner's.
- Test through the public site: claim with the code -> PIN issued (98 of 100 left) -> Linux build downloaded from prosper.qzz.io/dl, sha256 matched -> install.sh -> `prosper activate --pin` -> "Activated. Plan: pro".
- Site: landing v2 merged to main (live at prolu.indevs.in); the code and redeem steps are on /download/ and in the landing pricing card; "Open source" tag removed.
- Owner TODO still: revoke that Cloudflare API token (used again today) and rotate it, instabox key, Gmail app password, ADMIN_SECRET.

## 2026-10-18 launch offer inside the app
- New POST /activation/claim-launch (routes/activation.py): code + email -> Worker /launch/claim -> PIN -> same activate path. Setup wizard (routes/setup_page.html, step 2) and the UI License page (LicensePage.tsx) have a "Launch offer: 2 months free" box. Tests: tests/test_claim_launch.py (5 pass, mocked server).
- NOT in the shipped build (#62). Needs a new release build; the UI source change also needs the UI rebuilt. Lives on graphics/look-v1 (descends from the release branch), merge into the release branch to ship.
- Activated the owner's second PIN on the instabox test machine from a fresh download of the public Linux zip: "Activated. Plan: pro".

## 2026-10-18 evening: Paystack LIVE
- Live Paystack secret set in BOTH places: Worker `prosper-licensing` (`wrangler secret put PAYSTACK_SECRET_KEY`) and the box `/data/home/licensing/.dev.vars` (service `prosper-lic` restarted; the old test key is in `.dev.vars.test-key.bak`, chmod 600). The key value is NOT in git.
- Checked on the live site: `POST /orders/card {tier:"prosper",term:"month",email}` returns a checkout.paystack.com URL (order left unpaid). The key's balance call returns NGN.
- NOT yet verified: a real payment end to end (pay, PIN email, activate). Owner to pay the smallest amount once.
- Credentials: the Cloudflare token and the instabox key (pasted by the owner) are kept only in `/workspace/creds/` (mode 600, outside git). Owner should still rotate them, plus the live Paystack key that was pasted in chat.
- Release version chosen by the owner: 0.1.1 (release after the model finishes).

## 2026-10-19 Prosper 2B model: tests, hybrid mode, release 0.1.1
- Held-out unit test (48 units, 3 projects, same prompts, greedy, 3500 tokens): 2B v2 adapter vs DeepSeek-V4.1-Flash. File blocks 81.2% both; files that parse 100% (69 files) vs 88.6% (160); imports grounded 100% both; code per unit 3.3k vs 7.6k chars (reference 9.4k). Benchmark image `Docs/benchmark-assets/BENCHMARK-summary.png` has this as a second table.
- Whole games with the 2B alone (plan + units + merge, `scripts/serve_on_kaggle.py` behind a Cloudflare quick tunnel): 2 runs, neither playable, even with Jules (DeepSeek on River) repairing. It plans off-genre (laser combat module for breakout), rambles past the terminator, and the largest prompts crashed the server (520s).
- Fixes: `serve.py` stops at `=== END OF RESPONSE ===`, one generation at a time, keep-alive bytes, token cap, 413 on prompts over ~20k chars; default Prosper system prompt (identity answers "Prosper"; other system prompts still hallucinate the origin). `prosper-local` preset (`POST /api/providers/prosper-local`) declares `max_prompt_tokens` 6000 so the router skips it for big prompts (a 413 would park the provider for 10 min).
- Hybrid mode: `PROSPER_UNIT_PROVIDER=prosper-local` (builder.py) sends ordinary units to the local model first; planning, strong units and repair stay on the strong provider. First clean hybrid run: local model wrote gameplay_scene, escalated to River after failures; still in repair when last checked.
- Identity top-up: `make_identity_data.py --src prosper-v2 --sample 600`, `train_on_kaggle.py train --target 2b --dataset identity --init-adapter prosper-adapter-2bv2 --epochs 2 --lr 5e-5` pushed as kernel `prosper-lora-train-2b`; QUEUED on Kaggle for a long time (GPU quota or slot).
- Release 0.1.1 (branch `claude/prosper-repo-review-hpn2d2` fast-forwarded to graphics/look-v1): CircleCI project slug `gh/Celaris-dev1/Prosper`, pipeline #97 (Linux and Mac passed, version 0.1.1, dev bypass disabled, only the public key inside). Windows failed twice because the Chocolatey feed returned 503; config now installs Python from python.org (retries, choco fallback); Windows-only pipeline #101. Zips live in `/data/home/dl` on the box (served at prosper.qzz.io/dl/), 0.1.0 files kept.
- Not done: Windows/Mac installer tests, real Paystack payment test, token rotation (Cloudflare, instabox, CircleCI, River keys, Paystack live key), optional model download page, Hugging Face endpoint idea (needs an HF account/token).
