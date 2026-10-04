# Prosper licensing on Google Apps Script

Free, no server, no card, all from a phone browser. It sells Prosper by bank transfer, reads your bank's "money received" emails from your Gmail,
emails the customer a PIN, emails you about the sale, and activates licences for Prosper installs.

Customer flow: open the Web App link, pick a plan, get an exact amount (for example $49.37) and your account details, send it, and the page
updates when the money lands. Your PIN arrives by email. Renewals: open the same link and enter the old PIN. A reminder email goes out 5 days before a term ends.

## One-time setup (about 20 minutes, phone is fine)

Use "Desktop site" in your browser for script.google.com.

**1. Make the signing key pair.** Apps Script cannot make RSA keys. On Android install Termux (from F-Droid), then:

```
pkg install openssl
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out private.pem
openssl pkey -in private.pem -pubout -out public.pem
cat public.pem        # public half: send this to Claude to commit as core/license_public_key.pem (it is safe to share)
cat private.pem       # private half: paste it into step 4 and nowhere else. Never send it to anyone or any chat.
```
Back the private key up somewhere private (a password manager). If you lose it you must re-issue every licence; if it leaks anyone can mint licences.

**2. Install the code (one small paste).** In script.google.com create a new project, switch on the Google Apps Script API at script.google.com/home/usersettings, paste `bootstrap/appsscript.json` into the manifest and `bootstrap/Bootstrap.gs` into Code.gs, and Run `install`: it downloads the seven licensing files and the real manifest from a pinned commit of the public Pages repo (`Celaris-dev1.github.io`, folder `prosper-licensing`). After you change the code, copy it to that folder, commit, and update the commit hash in `Bootstrap.gs`.
In Project Settings tick "Show appsscript.json manifest file in editor" and replace its contents with this folder's `appsscript.json`.

**3. Run setup.** In the editor choose the function `setup` and press Run. Accept the permissions (Gmail read, send mail, Sheets). This creates a spreadsheet
called "Prosper licences" (you can open it on your phone to see orders and PINs) and makes a random `ADMIN_SECRET`.
Then run `installTrigger` once: it checks your inbox every minute.

**4. Fill the Script properties** (Project Settings > Script properties > Add):

| Property | Value |
|---|---|
| `LICENSE_PRIVATE_KEY` | the whole contents of private.pem, including the BEGIN and END lines |
| `BANK_ACCOUNT_HOLDER`, `BANK_ACCOUNT_NUMBER`, `BANK_ROUTING`, `BANK_ACCOUNT_TYPE`, `BANK_NAME` | your Grey (Lead) USD account details |
| `OWNER_EMAIL` | optional; sale emails go here (default: the Google account running the script) |

**Card payments (Paystack):** also add `PAYSTACK_SECRET_KEY`, `PAYSTACK_CURRENCY` (`NGN`, or `USD` only if Paystack enabled USD for your business), and optionally `PAYSTACK_MARKUP_PCT`. Prices are listed in dollars; with NGN the customer is charged the naira equivalent at the live rate (fetched automatically, cached 3 hours, sanity-checked; set `PAYSTACK_NGN_PER_USD` to a number to fix it, `PAYSTACK_NGN_FALLBACK` for when the feed is down). If Paystack enables USD for your business, set `PAYSTACK_CURRENCY=USD` and the customer is charged in dollars with no rate on our side. The script starts the payment with Paystack, and confirms it by asking Paystack's API (amount, currency and reference must all match) when the customer returns and again every minute; it needs no webhook. Start with a `sk_test_` key and switch to `sk_live_` when ready. The BANK_ properties are only needed for bank transfer.

Optional: `BANK_ALERT_SENDERS` (default `grey.co`), `BANK_CREDIT_WORDS`, `BANK_ORDER_HOURS` (default 48). Leave `BANK_REQUIRE_DKIM` unset.

**5. Deploy.** Deploy > New deployment > type "Web app" > Execute as "Me" > Who has access "Anyone" > Deploy. Copy the Web App URL (ends in `/exec`).
That URL is your activation server: set `PROSPER_ACTIVATION_SERVER_URL` to it in the Prosper release build (or let customers' installs use it as the default),
and put it on your website as the "Buy" link. After you change the code, use Deploy > Manage deployments > Edit > New version, so the URL stays the same.

**6. Test with a small real payment** before you launch: open the link, order the cheapest plan, send that exact amount from another account, and watch
for the PIN email. Grey's alert wording is not verified: if the payment does not match, send me one alert email (with your details blanked) and I will fit the parser.
Anything that does not match is listed in the `unmatched` sheet and you get an email; approve a real sale by hand (see Admin).

## Admin (from your phone)

Orders, PINs and unmatched deposits are in the spreadsheet. To approve or revoke, POST to the Web App URL with `?action=admin_confirm` (body `{"secret":"<ADMIN_SECRET>","id":"<order id>"}`),
`admin_revoke` (`{"secret":...,"pin":...}`), `admin_orders` or `admin_poll`. The secret is in Project Settings > Script properties. (An admin page is a good next step.)

## Limits and honesty

* Google limits: 6 minutes per run, about 90 minutes of trigger time per day, 100 emails per day on a free Google account, and quotas can change. A minute-by-minute check uses a few seconds a day.
* First request after a quiet period can take several seconds (cold start). The Prosper client allows 30 seconds.
* A bank licence is a paid term (30 days, or 365 days for ten months' price), not an automatic subscription. The server stops honouring it 3 days after the term ends.
* The script runs as you: anyone who gets into your Google account has the signing key. Turn on 2-Step Verification and use a strong password.
* Customers can see the page's source structure, never your script: only the output of `doGet`/`doPost` is public.
* Tested here with Google's services faked (Node), plus a real Prosper install activating against a fake of the Web App's redirect protocol. Not yet run on real Google: the step 6 test is the proof.
