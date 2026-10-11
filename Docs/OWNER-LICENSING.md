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

## Selling without Stripe: bank transfer (Grey / any USD account)

Built for an owner who cannot open a card processor. Code: `core/bank_transfer.py`, `routes/bank_payments.py`. Runs on **your** server beside the activation service.

```
customer: POST /payments/bank/order {tier, email, term}  ──► exact amount, e.g. $49.37 (plan price + 1–99 cents, unique per open order)
customer sends that amount to your account (ACH / FedNow / wire)
bank emails you "money received"  ──► server reads your inbox over IMAP (every 60 s)
alert matches the order's amount  ──► PIN issued, emailed to the customer, and a "Prosper sale" email comes to you
```

* The cents are the reference: nobody types a memo, and no two open orders share an amount. Orders expire after 48 h (`BANK_ORDER_HOURS`).
* **Forgery check:** the alert must come from `BANK_ALERT_SENDERS` (default `grey.co`) and carry `dkim=pass` for that domain in Authentication-Results (Gmail records it). A typed-up "You received $49.37" email passes neither. Leave `BANK_REQUIRE_DKIM=1`.
* **No guessing.** A deposit that matches no open order (fees took cents off, order expired, no order) is stored under "unmatched" and you are emailed. Approve a real one by hand: `POST /payments/bank/orders/<id>/confirm` with header `X-Prosper-Secret`. `GET /payments/bank/orders` lists open orders and unmatched deposits.
* **Terms, not subscriptions.** A bank licence is paid for 30 days (month) or 365 days (year = ten months' price). The activation service stops honouring it 3 days after the term ends; the customer renews with `renew_pin` on a new order, which extends the same PIN. Nobody is billed automatically; a reminder email before expiry is not built yet.
* **International wires:** the sender's bank or an intermediary may take a fee, so the amount arrives short and lands in "unmatched". Tell customers to pay the fee themselves ("OUR" charges) or use ACH/FedNow, and keep an eye on the unmatched list.
* **Setup (owner only):** set `BANK_ACCOUNT_HOLDER`, `BANK_ACCOUNT_NUMBER`, `BANK_ROUTING`, `BANK_NAME` (shown to customers; never commit them), `IMAP_USER` + `IMAP_PASSWORD` (a Gmail **app password**, with IMAP enabled), `PROSPER_OWNER_EMAIL`, `PROSPER_SECRET_KEY`, and an email provider (`RESEND_API_KEY`, SendGrid or SMTP) so the PIN reaches the customer. The poller starts by itself when the IMAP variables are set. Use a mailbox that only receives bank mail if you can: the app password gives read access to the whole inbox.
* **Grey's alert wording is not verified.** Parsing looks for a dollar amount on a line with a "received / credited / deposit / incoming / payment from" word, skipping balance and fee lines. Before launch, send yourself a test deposit and check it matches; adjust `BANK_CREDIT_WORDS` if Grey words it differently.

**No server and no card?** Run the same thing on Google Apps Script instead: `deploy/google-apps-script/` (the `.gs` files + README). It reads the bank alerts from your Gmail without an app password, emails PINs and sale notices from your Gmail, activates licences and serves the buy page, free, from a phone. Prosper installs reach it through `PROSPER_ACTIVATION_SERVER_URL` (the client in `core/activation_client.py` speaks both protocols). Both versions are tested; the Apps Script one has not yet run on real Google.

## Known limits (be honest with yourself about these)

* Everything runs on the customer's machine, so a determined person can edit the code. The gate stops casual use, forged tokens, shared PINs beyond the seat count and env tricks; it is not DRM.
* The licence token is valid 366 days; revocation and failed payments take effect through the 72-hour `/verify` check plus the 7-day grace, so up to about ten days after a cancellation.
* A licence token without a `machine_id` is not machine-bound: the activation service always binds it, so do not hand-issue unbound tokens for paying customers.
* `core/license_system.py` (Paystack) and `core/license_validator.py` (ProsperAuth) are older, separate licence systems used by the setup wizard and are not part of this chain. Decide whether to delete them; do not rely on them.

## The two free PINs

- **Free for life** (for everyone who applied at checkout): `python scripts/promo_tool.py lifetime --emails-file applicants.txt` prints one PIN per person. Asking again for the same email returns the same PIN. Each is its own PIN, so one can be revoked without touching the rest.
- **Launch code** (the first 100 people, 2 months free): `python scripts/promo_tool.py launch --cap 100 --days 60` prints one shared code. Each person who activates with it gets a personal PIN whose free term runs 60 days from their own first activation. The 101st gets "All of the launch spots have been taken." One machine counts as one person, so it cannot use up the spots. `promo_tool.py status CODE` shows how many are left.
- When a free term ends the licence stops working (after the usual 3 days of grace); the person pays through checkout, as for any licence. Both PIN types go through the same activation, seat, revoke and download-link paths as a paid PIN.
- Both default to the Solo plan; pass `--tier` for another.
