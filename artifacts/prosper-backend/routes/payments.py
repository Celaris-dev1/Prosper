"""
routes/payments.py — Prosper 3.08 Stripe Payment Routes
========================================================
3.08 changes:
  - PIN email sent automatically after checkout.session.completed
  - Subscription lifecycle webhooks fully handled:
      invoice.paid                  → un-flag PIN (re-activates after payment retry)
      invoice.payment_failed        → flag PIN, warn customer by email
      customer.subscription.deleted → revoke PIN immediately
      customer.subscription.updated → update tier / seats on PIN record
  - Stripe subscription_id stored on every PIN for lifecycle lookups

Endpoints:
  POST /payments/checkout          → create Stripe Checkout session, return URL
  POST /payments/webhook           → handle Stripe webhook events
  GET  /payments/success           → post-payment success page
  GET  /payments/cancel            → post-payment cancel page
  GET  /payments/pins              → list all PINs (admin, secret-gated)
  POST /payments/pins/revoke/{pin} → revoke a PIN (admin)

Environment variables:
  STRIPE_SECRET_KEY            — sk_live_... or sk_test_...
  STRIPE_WEBHOOK_SECRET        — whsec_...
  PROSPER_STRIPE_PRICE_SOLO    — price_... for $49/mo Solo tier
  PROSPER_STRIPE_PRICE_TEAM    — price_... for $249/mo Team tier
  PROSPER_STRIPE_PRICE_STUDIO  — price_... for $749/mo Studio tier
  PROSPER_STRIPE_PRICE_AGENCY  — price_... for $1999/mo Agency tier
  PROSPER_SUPPORT_EMAIL        — support email shown to customers
  RESEND_API_KEY               — (recommended) Resend email delivery
  SENDGRID_API_KEY             — (alternative) SendGrid delivery
  SMTP_HOST / SMTP_PORT /
  SMTP_USER / SMTP_PASSWORD    — (alternative) SMTP delivery
  PROSPER_FROM_EMAIL           — sender address (default: noreply@prolu.dev)
"""
from __future__ import annotations

import os
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from core.pin_generator import (
    list_pins, record_pin, revoke_pin, tier_price_id, TIER_SEATS,
    find_pin_by_subscription_id, find_pin_by_session_id, flag_pin_payment_failed,
    unflag_pin_payment_failed, update_pin_tier,
)
from core.emailer import send_pin_email, send_subscription_event_email

router = APIRouter(prefix="/payments", tags=["3.08. Payments"])

SUPPORT_EMAIL = os.getenv("PROSPER_SUPPORT_EMAIL", "support@prolu.dev")

# ── Pricing table ──────────────────────────────────────────────────────────────
TIERS = {
    "solo":    {"name": "Solo",    "price_usd": 49,   "interval": "month"},
    "team":    {"name": "Team",    "price_usd": 249,  "interval": "month"},
    "studio":  {"name": "Studio",  "price_usd": 749,  "interval": "month"},
    "agency":  {"name": "Agency",  "price_usd": 1999, "interval": "month"},
}


def _stripe():
    import stripe
    key = os.getenv("STRIPE_SECRET_KEY", "")
    if not key:
        raise HTTPException(502, "Stripe not configured. Add STRIPE_SECRET_KEY in Settings → API Keys.")
    stripe.api_key = key
    return stripe


def _base_url(request: Request) -> str:
    fwd_proto = request.headers.get("x-forwarded-proto", "")
    fwd_host  = request.headers.get("x-forwarded-host", "")
    if fwd_host:
        scheme = fwd_proto or "https"
        return f"{scheme}://{fwd_host}"
    return str(request.base_url).rstrip("/")


def _tier_from_price_id(price_id: str) -> str:
    mapping = {
        os.getenv("PROSPER_STRIPE_PRICE_SOLO",   ""): "solo",
        os.getenv("PROSPER_STRIPE_PRICE_TEAM",   ""): "team",
        os.getenv("PROSPER_STRIPE_PRICE_STUDIO", ""): "studio",
        os.getenv("PROSPER_STRIPE_PRICE_AGENCY", ""): "agency",
    }
    return mapping.get(price_id, "")


def _tier_rank(tier: str) -> int:
    return {"solo": 1, "team": 2, "studio": 3, "agency": 4}.get(tier, 0)


# ── Checkout session ──────────────────────────────────────────────────────────
class CheckoutRequest(BaseModel):
    tier: str
    email: str = ""


@router.post("/checkout")
async def create_checkout(body: CheckoutRequest, request: Request):
    """Create a Stripe Checkout session for the given tier."""
    tier = body.tier.lower()
    if tier not in TIERS:
        raise HTTPException(400, f"Unknown tier '{tier}'. Valid: {list(TIERS)}")

    stripe   = _stripe()
    price_id = tier_price_id(tier)
    base     = _base_url(request)

    if price_id:
        line_items = [{"price": price_id, "quantity": 1}]
        mode = "subscription"
    else:
        tier_info = TIERS[tier]
        line_items = [{
            "price_data": {
                "currency": "usd",
                "unit_amount": tier_info["price_usd"] * 100,
                "recurring": {"interval": tier_info["interval"]},
                "product_data": {
                    "name": f"Prosper {tier_info['name']}",
                    "description": f"{TIER_SEATS.get(tier, 1)} seat(s) — autonomous AI agent platform",
                },
            },
            "quantity": 1,
        }]
        mode = "subscription"

    session_kwargs = {
        "payment_method_types": ["card"],
        "line_items":           line_items,
        "mode":                 mode,
        "success_url":          f"{base}/payments/success?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url":           f"{base}/payments/cancel",
        "metadata":             {"tier": tier},
        "allow_promotion_codes": True,
        "subscription_data":    {"metadata": {"tier": tier}},
    }
    if body.email:
        session_kwargs["customer_email"] = body.email

    session = stripe.checkout.Session.create(**session_kwargs)
    return {"checkout_url": session.url, "session_id": session.id}


# ── Webhook ───────────────────────────────────────────────────────────────────
@router.post("/webhook")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhook events.

    Register this URL in Stripe Dashboard → Developers → Webhooks:
      https://<your-domain>/payments/webhook

    Enable these events:
      checkout.session.completed
      invoice.paid
      invoice.payment_failed
      customer.subscription.deleted
      customer.subscription.updated
    """
    payload = await request.body()
    sig     = request.headers.get("stripe-signature", "")
    secret  = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    # Fail closed. Without a signing secret anyone could post a fake "purchase completed" and be issued a paid PIN, so an unconfigured
    # webhook refuses everything. Only a developer build (core.release) may skip the check, for local testing.
    import json
    from core.release import license_bypass_active
    from core.stripe_signature import SignatureError, verify as _verify_sig
    if secret:
        try:
            _verify_sig(payload, sig, secret)
        except SignatureError as e:
            raise HTTPException(400, f"Invalid webhook signature: {e}")
    elif license_bypass_active():
        print("⚠️  STRIPE_WEBHOOK_SECRET is not set: accepting an UNSIGNED webhook (developer build only)")
    else:
        raise HTTPException(503, "Webhook signing secret is not configured (STRIPE_WEBHOOK_SECRET); refusing unsigned events.")
    try:
        event = json.loads(payload)
    except ValueError:
        raise HTTPException(400, "Webhook body is not JSON")

    etype = event["type"]

    # ── New purchase ────────────────────────────────────────────────────────
    if etype == "checkout.session.completed":
        session         = event["data"]["object"]
        tier            = (session.get("metadata") or {}).get("tier", "solo")
        email           = (session.get("customer_details") or {}).get("email", "")
        subscription_id = session.get("subscription", "")
        if tier not in TIERS:
            raise HTTPException(400, f"Unknown tier {tier!r} in the checkout session")
        if session.get("payment_status", "paid") not in ("paid", "no_payment_required"):
            return {"received": True, "ignored": "not paid yet"}           # an asynchronous payment that has not cleared: Stripe sends another event when it does
        if find_pin_by_session_id(session.get("id", "")):
            return {"received": True, "duplicate": True}                    # Stripe retried this event: the customer already has a PIN

        pin = record_pin(
            tier=tier,
            customer_email=email,
            stripe_session_id=session["id"],
            stripe_customer_id=session.get("customer", ""),
            stripe_subscription_id=subscription_id,
            amount_cents=session.get("amount_total", 0),
            currency=session.get("currency", "usd"),
        )

        seats = TIER_SEATS.get(tier, 1)
        print(f"✅ New purchase — tier={tier} email={email} PIN={pin} sub={subscription_id}")
        send_pin_email(to=email, pin=pin, tier=tier, seats=seats)

    # ── Renewal / successful payment ────────────────────────────────────────
    elif etype == "invoice.paid":
        invoice = event["data"]["object"]
        sub_id  = invoice.get("subscription", "")
        if sub_id:
            unflag_pin_payment_failed(sub_id)
            print(f"✅ Invoice paid — subscription {sub_id} re-activated")

    # ── Payment failure ─────────────────────────────────────────────────────
    elif etype == "invoice.payment_failed":
        invoice       = event["data"]["object"]
        sub_id        = invoice.get("subscription", "")
        email         = invoice.get("customer_email", "")
        attempt_count = invoice.get("attempt_count", 1)
        next_attempt  = invoice.get("next_payment_attempt")

        if sub_id:
            flag_pin_payment_failed(sub_id)
            print(f"⚠️  Payment failed — subscription {sub_id} attempt #{attempt_count}")

        if email:
            import datetime
            retry_str = ""
            if next_attempt:
                dt = datetime.datetime.utcfromtimestamp(next_attempt).strftime("%B %d, %Y")
                retry_str = f"<p>Stripe will automatically retry on <strong>{dt}</strong>.</p>"

            send_subscription_event_email(
                to=email,
                subject="Action required: Prosper payment failed",
                body_html=f"""
                <p>We were unable to process your Prosper subscription payment
                (attempt #{attempt_count}).</p>
                {retry_str}
                <p>Please update your payment method in the
                <a href="https://billing.stripe.com">billing portal</a>
                to keep your license active. If payment ultimately fails after all
                retries, your license will be revoked.</p>
                <p>Questions? <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
                """,
            )

    # ── Subscription cancelled ──────────────────────────────────────────────
    elif etype == "customer.subscription.deleted":
        sub    = event["data"]["object"]
        sub_id = sub.get("id", "")

        if sub_id:
            record = find_pin_by_subscription_id(sub_id)
            if record:
                revoke_pin(record["pin"])
                print(f"🚫 Subscription cancelled — PIN {record['pin']} revoked (sub={sub_id})")
                to = record.get("customer_email", "")
                if to:
                    send_subscription_event_email(
                        to=to,
                        subject="Your Prosper subscription has ended",
                        body_html=f"""
                        <p>Your Prosper subscription has been cancelled and your license
                        (<code>{record["pin"]}</code>) has been deactivated.</p>
                        <p>You can reactivate at any time by starting a new subscription.</p>
                        <p>Your memory and project data are preserved for 30 days.</p>
                        <p>Questions? <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
                        """,
                    )
            else:
                print(f"⚠️  Subscription deleted but no PIN found for sub={sub_id}")

    # ── Subscription changed (upgrade / downgrade) ──────────────────────────
    elif etype == "customer.subscription.updated":
        sub    = event["data"]["object"]
        sub_id = sub.get("id", "")

        if sub_id:
            record = find_pin_by_subscription_id(sub_id)
            if record:
                new_tier = sub.get("metadata", {}).get("tier", "")
                if not new_tier:
                    items = sub.get("items", {}).get("data", [])
                    if items:
                        price_id = items[0].get("price", {}).get("id", "")
                        new_tier = _tier_from_price_id(price_id)

                if new_tier not in TIERS:
                    new_tier = ""                                           # an unknown plan name never changes a customer's tier
                if new_tier and new_tier != record.get("tier"):
                    old_tier = record.get("tier", "unknown")
                    update_pin_tier(record["pin"], new_tier)
                    print(f"🔄 Subscription updated — PIN {record['pin']} tier {old_tier} → {new_tier}")

                    to = record.get("customer_email", "")
                    if to:
                        action    = "upgraded" if _tier_rank(new_tier) > _tier_rank(old_tier) else "downgraded"
                        new_seats = TIER_SEATS.get(new_tier, 1)
                        send_subscription_event_email(
                            to=to,
                            subject=f"Your Prosper plan has been {action}",
                            body_html=f"""
                            <p>Your Prosper subscription has been {action} to
                            <strong>{new_tier.capitalize()}</strong>
                            ({new_seats} seat{"s" if new_seats != 1 else ""}).</p>
                            <p>Your existing PIN <code>{record["pin"]}</code> has been updated —
                            no re-activation required.</p>
                            <p>Questions? <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
                            """,
                        )
            else:
                print(f"ℹ️  Subscription updated but no PIN found for sub={sub_id} (pre-3.08 customer)")

    else:
        print(f"ℹ️  Unhandled Stripe event: {etype}")

    return {"received": True}


# ── Success / cancel pages ────────────────────────────────────────────────────
@router.get("/success", response_class=HTMLResponse)
async def payment_success(session_id: str = ""):
    return f"""<!DOCTYPE html>
<html><head><title>Prosper — Thank You!</title>
<meta charset="UTF-8">
<style>
  body{{margin:0;background:#0a0a0f;color:#e5e7eb;font-family:Inter,sans-serif;
       display:flex;align-items:center;justify-content:center;min-height:100vh;}}
  .card{{background:#111827;border:1px solid #1f2937;border-radius:16px;
         padding:48px;max-width:480px;text-align:center;}}
  h1{{font-size:2rem;margin:0 0 12px;color:#22c55e;}}
  p{{color:#9ca3af;line-height:1.6;}}
  a{{color:#6366f1;text-decoration:none;}}
  .note{{background:#1f2937;border-radius:8px;padding:16px;margin:24px 0;
         font-size:14px;color:#d1d5db;}}
</style></head>
<body><div class="card">
  <div style="font-size:3rem;margin-bottom:16px;">✅</div>
  <h1>Payment confirmed!</h1>
  <p>Your activation PIN is on its way to your inbox. Check your email (including spam).</p>
  <div class="note">
    <strong>Next step:</strong> Find the PIN email, then go to
    <strong>Settings → Activate License</strong> in your Prosper instance.
  </div>
  <p style="font-size:13px;">Questions? <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
</div></body></html>"""


@router.get("/cancel", response_class=HTMLResponse)
async def payment_cancel():
    return """<!DOCTYPE html>
<html><head><title>Prosper — Cancelled</title><meta charset="UTF-8">
<style>
  body{margin:0;background:#0a0a0f;color:#e5e7eb;font-family:Inter,sans-serif;
       display:flex;align-items:center;justify-content:center;min-height:100vh;}
  .card{background:#111827;border:1px solid #1f2937;border-radius:16px;
        padding:48px;max-width:480px;text-align:center;}
  h1{font-size:1.8rem;margin:0 0 12px;}
  p{color:#9ca3af;}
  a{color:#6366f1;text-decoration:none;font-weight:600;}
</style></head>
<body><div class="card">
  <div style="font-size:3rem;margin-bottom:16px;">↩️</div>
  <h1>Payment cancelled</h1>
  <p>No charge was made. <a href="/">Return to Prosper</a> whenever you're ready.</p>
</div></body></html>"""


# ── Admin: list / revoke PINs ─────────────────────────────────────────────────
def _admin_check(request: Request):
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    header = request.headers.get("X-Prosper-Secret", "")
    if secret and header != secret:
        raise HTTPException(401, "Unauthorized")


@router.get("/pins")
async def admin_list_pins(request: Request):
    _admin_check(request)
    return {"pins": list_pins()}


@router.post("/pins/revoke/{pin}")
async def admin_revoke_pin(pin: str, request: Request):
    _admin_check(request)
    ok = revoke_pin(pin)
    if not ok:
        raise HTTPException(404, f"PIN not found: {pin}")
    return {"revoked": pin}
