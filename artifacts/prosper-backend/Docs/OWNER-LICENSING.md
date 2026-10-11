
## Card payments (Paystack)

Customers see dollar prices. Today the Paystack account accepts only naira (a USD charge is refused with "Currency not supported by merchant").
Ask Paystack to enable USD; then set `PAYSTACK_CURRENCY=USD`, the customer pays dollars and Paystack settles naira to you, and no rate is needed.
Until then the checkout converts the dollar price at `PAYSTACK_USD_NGN` and shows both numbers. Set the rate a little above the market rate to cover
fees and drift, and revisit it when the naira moves.

Set on the licence/payments server (never in a repo):

- `PAYSTACK_SECRET_KEY` the live secret key (use a `sk_test_` key while testing)
- `PAYSTACK_USD_NGN` naira per dollar, for example `1600`
- `PROSPER_PUBLIC_URL` the public address of the server (the customer returns to `/payments/paystack/return`)

In the Paystack dashboard (Settings, API Keys and Webhooks) set the webhook URL to `https://<your server>/payments/paystack/webhook`.

How it works: `POST /payments/paystack/checkout {tier, email, term, renew_pin}` returns a Paystack page URL. After payment Paystack calls the
webhook; the server checks the HMAC-SHA512 signature, then asks Paystack to verify the reference, checks status, currency and amount, and only
then issues (or extends) the PIN with a paid term, exactly like a bank-transfer sale. A retried webhook never issues a second PIN. Without
`PAYSTACK_SECRET_KEY` the webhook refuses everything.

`GET /payments/paystack/info` shows whether it is configured and the naira price of every plan.

The test suite hits Paystack's real test API only when `PAYSTACK_LIVE_TEST_KEY` is set to a `sk_test_` key.
