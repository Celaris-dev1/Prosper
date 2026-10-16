# Prosper licensing on Cloudflare Workers

Replaces the Apps Script version and the Vyce VPS. Buy page, bank-transfer matching (Gmail), Paystack, PIN email, activation.
Free plan is enough. Storage is SQLite inside a Durable Object; a cron runs every minute to read the bank mail.

## Deploy (works from a phone browser)
1. Cloudflare dashboard -> Workers & Pages -> Create -> Import a repository -> pick `Prosper`.
2. Root directory: `deploy/cloudflare-worker`. Deploy command: `npx wrangler deploy`.
3. Worker -> Settings -> Variables and Secrets. Add as **Secrets**:
   - `LICENSE_PRIVATE_KEY` : contents of `/etc/prosper/keys/license_private.pem` (public half must be fingerprint `9f5f0d419b32963c`)
   - `ADMIN_SECRET` : any long random string
   - `GMAIL_USER` : proluog@gmail.com, `GMAIL_APP_PASSWORD` : the 16-character app password
   - `OWNER_EMAIL`, `BANK_ACCOUNT_HOLDER`, `BANK_ACCOUNT_NUMBER`, `BANK_ROUTING`, `BANK_NAME`
   - optional: `PAYSTACK_SECRET_KEY`, `PLANS_JSON` (e.g. `{"solo":{"usd":49,"seats":1,"tier":"pro"}}`)
4. Point Prosper at it: `PROSPER_ACTIVATION_SERVER_URL=https://<worker>.workers.dev`, and the site's Buy link to `<worker>/buy`.

## Routes
`GET /buy`, `GET /info`, `POST /orders`, `POST /orders/card`, `GET /orders/:id`, `GET /paystack/return`,
`POST /activate`, `/verify`, `/deactivate` (what `core/activation_client.py` calls),
`POST /admin/{orders,confirm,revoke,import_pin,poll}` with `{"secret": ADMIN_SECRET, ...}`.

## Notes
- Bank mail is trusted only from `BANK_ALERT_SENDERS` (default `grey.co`) with a Gmail-recorded dkim/dmarc pass.
- Default plan is one: `prosper` $25/month, $250/year. Override with `PLANS_JSON`.
- Old PINs: `POST /admin/import_pin`.
- Tests: `npm test` (Node 22+).
