# Beta and launch checklist

Tick each item. "Owner" items need the owner's accounts or keys; nothing here can be done by code alone.

## 1. Secrets (blockers)

- [ ] **Owner: revoke and rotate every key found committed in `litellm_config.yaml`, `litellm_config (copy 1).yaml` and `litellm_config_v551.yaml`** (providers: NVIDIA `nvapi-`, Groq `gsk_`, Cerebras `csk-`, and one `sk-nry-` key). They are in git history, so deleting the files is not enough; the keys must be revoked.
- [ ] Move those configs to `os.environ/NAME` references and keep real values in the git-ignored `.env`.
- [ ] Revoke every token pasted into chat during development (Hugging Face and any others).
- [ ] Re-run the scan: `git grep -InE "hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|sk_live_|whsec_|nvapi-|gsk_|csk-|AKIA|ghp_|BEGIN [A-Z ]*PRIVATE KEY"` returns nothing but test fixtures.

## 2. Gates (automated)

- [ ] `python -m conductor.packs validate`: 0 problems.
- [ ] `python -m conductor.packs regress --jobs 1`: every pack passes (parallel browsers give false failures).
- [ ] `pytest tests`: no failure outside the known older set (`test_cc*`, `test_memory_flywheel`, `test_regression`, `test_l3_integration`, `test_godot_wirer_scenes`, `test_curated_kits`).
- [ ] `python scripts/make_release.py --strict` passes on a clean checkout.
- [ ] Release build has `PROSPER_DEV_MODE` off (the licence bypass).

## 3. Human playtest

- [ ] `python scripts/playtest_kit.py sheets Docs/playtest`, then give each tester 3 to 5 sheets across phone and desktop.
- [ ] Collect scores in a CSV and run `python scripts/playtest_kit.py aggregate feedback.csv`.
- [ ] Fix every template that scores under 3.5, in the pipeline and not by hand in one game, then re-run section 2.

## 4. Money and licensing (owner)

- [ ] Generate production signing keys with `scripts/license_tool.py`; keep private keys offline.
- [ ] Deploy the activation service (`scripts/run_activation_server.py`) with HTTPS.
- [ ] Create Stripe products, set the webhook endpoint, store the webhook secret in the server environment only.
- [ ] Configure email delivery for PINs.
- [ ] Lawyer review of `Docs/TERMS-draft.md`; publish terms and privacy policy.
- [ ] Test a real purchase end to end in Stripe test mode, then live mode with a refund.
- See `Docs/OWNER-LICENSING.md` for the steps.

## 5. Beta

- [ ] 10 to 20 invited users, with a way to report bugs.
- [ ] Watch activation, install and crash reports for a week before opening up.
- [ ] Decide the go/no-go against sections 1 to 4.
- [ ] Jules (the post-merge repair agent, `conductor/repair_agent.py`) runs on the `opencode` command (`npm i -g opencode-ai`; free model `opencode/big-pickle`, no key). Without it every play-gate failure falls back to regenerating whole units, which is slower and costs more LLM calls. Install it wherever builds run (this was missing in the dev sandbox until the benchmark) or have the installer check for it. Jules stays ON, including in benchmarks.
- [ ] Provider capacity: one hcn kimi-k3 key serves about one request at a time and NVIDIA glm-5.3 about four to five (see Docs/BENCHMARK-prelaunch.md once written). Add keys or queue builds before inviting more than a handful of users at once.

## 6. Not done yet (be honest in marketing)

- Prosper's own LLM pipeline has not built a game end to end; templates were hand-written.
- Balance is tuned against bots only.
- Phaser add-ons, Phaser screenshot baselines and Phaser phone polish are Phase 5.
- Godot arena is parked (no Godot binary in the dev container). 3D model generation is not working there.
