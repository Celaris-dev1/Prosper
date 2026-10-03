# Prosper licensing: how it works and what only the owner can do

## The chain

```
customer pays (Stripe Checkout) ──► Stripe webhook ──► PIN issued (core/pin_generator) ──► PIN emailed
customer's Prosper:  Activate with PIN ──► activation service ──► signed licence token (RS256) ──► saved on the customer's machine
every request:  licence gate (core/license_gate.py) ──► core/license_verifier.check_license() ──► allowed / HTTP 402
every 72 h:     verifier ──► activation service /verify ──► revoked or payment failed? -> 7-day grace, then locked
pack install:   installer ──► tier from the licence (free / pro / studio) ──► signed paid packs only, checked against the shipped key
```

Plans (what checkout sells) map to store tiers: solo, team = **pro**; studio, agency, enterprise = **studio**. Seats per plan: solo 1, team 5, studio 20, agency 100.

## What a release build does (all tested)

* Ignores `PROSPER_DEV_MODE`, `PROSPER_SKIP_LICENSE` and `DEBUG`.
* Trusts only `core/license_public_key.pem` for licences and `conductor/packs/pack_signing_public.pem` for packs. An environment variable or flag cannot supply another key.
* Refuses every API call and websocket without a valid licence (HTTP 402), except health, setup, activation, the UI's own files and the purchase endpoints. Default deny: a failing licence check counts as no licence.
* Fails a build whose assets carry a licence it may not sell (non-commercial, unnamed author) unless `PROSPER_LICENSE_BLOCK=0`.
* The installer never grants a higher tier than the licence.

## Steps only you can do (nothing here can be done from the repository)

1. **Make the licence signing key (once, ever).**
   `python scripts/license_tool.py keygen --private ~/secrets/prosper_license_private.pem`
   Commit `core/license_public_key.pem`. Keep the private key off every repo and every customer machine. Losing it means re-issuing every licence; leaking it lets anyone mint licences.
2. **Make the pack signing key.**
   `python -m conductor.packs keygen --out ~/secrets/` then commit `pack_signing_public.pem` as `conductor/packs/pack_signing_public.pem`. Sign paid packs with `python -m conductor.packs sign <ids> --key ~/secrets/pack_signing_private.pem`, then build the store index with `python -m conductor.packs index --out index.json --key <that key>`.
3. **Run the activation service on your own server** (HTTPS reverse proxy in front):
   `PROSPER_LICENSE_PRIVATE_KEY_PATH=~/secrets/prosper_license_private.pem python scripts/run_activation_server.py --port 8100`
   Customers' installs reach it through `PROSPER_ACTIVATION_SERVER_URL` (default `https://activation.prolu.dev`, which must point at this service).
   The service and the Stripe routes (`routes/payments.py`) run on **your** server. Back up the PIN store (`pins.json` in the licence folder): it is the record of who paid.
4. **Stripe.** Create the four recurring prices; set `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` (the signing secret of the endpoint `https://<your-domain>/payments/webhook`) and `PROSPER_STRIPE_PRICE_SOLO/TEAM/STUDIO/AGENCY`. Enable the events: checkout.session.completed, invoice.paid, invoice.payment_failed, customer.subscription.updated, customer.subscription.deleted. Without the webhook secret the webhook refuses everything (on purpose).
5. **Email.** One of `RESEND_API_KEY`, `SENDGRID_API_KEY` or SMTP, so the PIN reaches the customer.
6. **Build a release.** On a clean checkout with none of the owner secrets in the environment: `python scripts/make_release.py --strict` (needs both public keys, no private key anywhere in the repo), then ship that tree.
7. **Rotate the old secrets** (Vyce/Gonka keys, reused Celaris passwords): they remain in git history.

## Known limits (be honest with yourself about these)

* Everything runs on the customer's machine, so a determined person can edit the code. The gate stops casual use, forged tokens, shared PINs beyond the seat count and env tricks; it is not DRM.
* The licence token is valid 366 days; revocation and failed payments take effect through the 72-hour `/verify` check plus the 7-day grace, so up to about ten days after a cancellation.
* A licence token without a `machine_id` is not machine-bound: the activation service always binds it, so do not hand-issue unbound tokens for paying customers.
* `core/license_system.py` (Paystack) and `core/license_validator.py` (ProsperAuth) are older, separate licence systems used by the setup wizard and are not part of this chain. Decide whether to delete them; do not rely on them.
