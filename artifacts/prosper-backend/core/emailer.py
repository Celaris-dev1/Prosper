"""
core/emailer.py — Prosper 3.08 Email Delivery
===============================================
Sends transactional emails (PIN delivery, subscription events).

Provider priority:
  1. Resend   — RESEND_API_KEY             (recommended, 3 000 free/mo)
  2. SendGrid — SENDGRID_API_KEY           (100 free/day)
  3. Brevo    — BREVO_API_KEY              (300 free/day; a single verified sender address is enough, no domain)
  4. SMTP     — SMTP_HOST / SMTP_PORT /
                SMTP_USER / SMTP_PASSWORD  (any SMTP server)

Set PROSPER_FROM_EMAIL to your verified sender address.
Set PROSPER_SUPPORT_EMAIL for the reply-to / footer address.

If no provider is configured the function logs the PIN and raises
EmailNotConfiguredError — the webhook still returns 200 so Stripe
does not retry, but the PIN is always written to the PIN database.
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

# ── Config ────────────────────────────────────────────────────────────────────
FROM_EMAIL    = os.getenv("PROSPER_FROM_EMAIL",   "noreply@prolu.dev")
SUPPORT_EMAIL = os.getenv("PROSPER_SUPPORT_EMAIL", "support@prolu.dev")


class EmailNotConfiguredError(RuntimeError):
    """Raised when no email provider is configured."""


# ── Templates ─────────────────────────────────────────────────────────────────
def _pin_html(pin: str, tier: str, seats: int) -> str:
    tier_label = tier.capitalize()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Your Prosper License</title>
<style>
  body {{ margin:0; background:#0a0a0f; font-family:Inter,sans-serif; color:#e5e7eb; }}
  .wrap {{ max-width:560px; margin:48px auto; padding:0 16px; }}
  .card {{ background:#111827; border:1px solid #1f2937; border-radius:16px; padding:40px; }}
  h1 {{ font-size:1.6rem; margin:0 0 8px; color:#a78bfa; }}
  .sub {{ color:#9ca3af; margin:0 0 32px; font-size:0.95rem; }}
  .pin-box {{ background:#0d1117; border:2px solid #6366f1; border-radius:12px;
              padding:24px; text-align:center; margin:24px 0; }}
  .pin {{ font-family:monospace; font-size:2rem; letter-spacing:0.15em;
          color:#e5e7eb; font-weight:700; }}
  .tier-badge {{ display:inline-block; background:#1e1b4b; color:#818cf8;
                 border-radius:999px; padding:4px 14px; font-size:0.8rem;
                 font-weight:600; margin-top:10px; }}
  .steps {{ background:#1f2937; border-radius:10px; padding:20px 24px; margin:24px 0; }}
  .steps h3 {{ margin:0 0 12px; font-size:0.95rem; color:#d1d5db; }}
  .steps ol {{ margin:0; padding-left:20px; color:#9ca3af; font-size:0.9rem; line-height:1.8; }}
  .steps code {{ background:#111827; color:#a78bfa; padding:2px 6px; border-radius:4px;
                 font-size:0.85rem; }}
  .footer {{ text-align:center; color:#6b7280; font-size:0.8rem; margin-top:24px; }}
  a {{ color:#6366f1; text-decoration:none; }}
</style>
</head>
<body><div class="wrap"><div class="card">
  <h1>Your Prosper License is Ready</h1>
  <p class="sub">Thank you for your purchase. Here is your activation PIN.</p>

  <div class="pin-box">
    <div class="pin">{pin}</div>
    <div class="tier-badge">{tier_label} — {seats} seat{"s" if seats != 1 else ""}</div>
  </div>

  <div class="steps">
    <h3>How to activate</h3>
    <ol>
      <li>Open Prosper. The first-run setup asks for your PIN. Already set up? Go to <strong>Settings → More tools → Licence</strong></li>
      <li>Paste your PIN: <code>{pin}</code></li>
      <li>Click <strong>Activate</strong> — done!</li>
    </ol>
    <p style="margin:12px 0 0;font-size:0.85rem;color:#6b7280;">
      Or via CLI: <code>prosper activate --pin {pin}</code>
    </p>
  </div>

  <p style="color:#9ca3af;font-size:0.9rem;line-height:1.7;">
    Keep this PIN safe — it is tied to your subscription and cannot be regenerated.
    Your license will remain active as long as your subscription is current.
  </p>

  <div class="footer">
    Questions? <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a><br>
    <span style="color:#374151;">Prosper — Autonomous AI Agent Platform</span>
  </div>
</div></div></body></html>"""


def _pin_text(pin: str, tier: str, seats: int) -> str:
    return f"""Your Prosper License is Ready
==============================

Tier  : {tier.capitalize()}
Seats : {seats}
PIN   : {pin}

How to activate:
  1. Open Prosper. The first-run setup asks for your PIN.
     Already set up? Go to Settings → More tools → Licence
  2. Enter your PIN: {pin}
  3. Click Activate

Or via CLI:
  prosper activate --pin {pin}

Keep this PIN safe — it is tied to your subscription.

Questions? {SUPPORT_EMAIL}
"""


def _event_html(subject: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<style>
  body {{ margin:0; background:#0a0a0f; font-family:Inter,sans-serif; color:#e5e7eb; }}
  .wrap {{ max-width:480px; margin:40px auto; padding:0 16px; }}
  .card {{ background:#111827; border:1px solid #1f2937; border-radius:14px; padding:32px; }}
  h2 {{ margin:0 0 16px; font-size:1.2rem; color:#e5e7eb; }}
  p {{ color:#9ca3af; line-height:1.7; }}
  a {{ color:#6366f1; }}
  .footer {{ text-align:center; color:#6b7280; font-size:0.8rem; margin-top:20px; }}
</style></head>
<body><div class="wrap"><div class="card">
  <h2>{subject}</h2>
  {body}
  <div class="footer">
    <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a> — Prosper
  </div>
</div></div></body></html>"""


# ── Provider implementations ──────────────────────────────────────────────────
def _send_via_resend(to: str, subject: str, html: str, text: str) -> None:
    import httpx
    key = os.getenv("RESEND_API_KEY", "")
    resp = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "from":    FROM_EMAIL,
            "to":      [to],
            "subject": subject,
            "html":    html,
            "text":    text,
            "reply_to": SUPPORT_EMAIL,
        },
        timeout=15.0,
    )
    resp.raise_for_status()


def _send_via_sendgrid(to: str, subject: str, html: str, text: str) -> None:
    import httpx
    key = os.getenv("SENDGRID_API_KEY", "")
    resp = httpx.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "personalizations": [{"to": [{"email": to}]}],
            "from": {"email": FROM_EMAIL},
            "reply_to": {"email": SUPPORT_EMAIL},
            "subject": subject,
            "content": [
                {"type": "text/plain", "value": text},
                {"type": "text/html",  "value": html},
            ],
        },
        timeout=15.0,
    )
    resp.raise_for_status()


def _send_via_brevo(to: str, subject: str, html: str, text: str) -> None:
    import httpx
    from email.utils import parseaddr
    name, addr = parseaddr(FROM_EMAIL)
    sender = {"email": addr or FROM_EMAIL}
    if name:
        sender["name"] = name
    resp = httpx.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": os.getenv("BREVO_API_KEY", ""), "Content-Type": "application/json", "accept": "application/json"},
        json={
            "sender": sender,
            "to": [{"email": to}],
            "replyTo": {"email": SUPPORT_EMAIL},
            "subject": subject,
            "htmlContent": html,
            "textContent": text,
        },
        timeout=15.0,
    )
    resp.raise_for_status()


def _send_via_smtp(to: str, subject: str, html: str, text: str) -> None:
    host     = os.getenv("SMTP_HOST", "")
    port     = int(os.getenv("SMTP_PORT", "587"))
    user     = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASSWORD", "")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = FROM_EMAIL
    msg["To"]      = to
    msg["Reply-To"] = SUPPORT_EMAIL
    msg.attach(MIMEText(text, "plain"))
    msg.attach(MIMEText(html, "html"))

    context = ssl.create_default_context()
    with smtplib.SMTP(host, port, timeout=15) as server:
        server.ehlo()
        server.starttls(context=context)
        if user:
            server.login(user, password)
        from email.utils import parseaddr
        server.sendmail(parseaddr(FROM_EMAIL)[1] or FROM_EMAIL, [to], msg.as_string())   # the envelope sender is the bare address even when FROM is "Name <address>"


def send_email(to: str, subject: str, html: str, text: str) -> str:
    """
    Send an email via the first available provider.
    Returns the provider name used.
    Raises EmailNotConfiguredError if no provider is configured.
    """
    if os.getenv("RESEND_API_KEY"):
        _send_via_resend(to, subject, html, text)
        return "resend"

    if os.getenv("SENDGRID_API_KEY"):
        _send_via_sendgrid(to, subject, html, text)
        return "sendgrid"

    if os.getenv("BREVO_API_KEY"):
        _send_via_brevo(to, subject, html, text)
        return "brevo"

    smtp_host = os.getenv("SMTP_HOST", "")
    if smtp_host:
        _send_via_smtp(to, subject, html, text)
        return "smtp"

    raise EmailNotConfiguredError(
        "No email provider configured. Set RESEND_API_KEY, SENDGRID_API_KEY, BREVO_API_KEY, "
        "or SMTP_HOST / SMTP_USER / SMTP_PASSWORD."
    )


# ── Public helpers ─────────────────────────────────────────────────────────────
def send_pin_email(to: str, pin: str, tier: str, seats: int) -> Optional[str]:
    """
    Send a customer their activation PIN.
    Returns provider name on success, None if no provider configured (PIN is
    still saved to the database — operator sees it in server logs / /payments/pins).
    """
    subject = f"Your Prosper {tier.capitalize()} License PIN"
    html    = _pin_html(pin, tier, seats)
    text    = _pin_text(pin, tier, seats)
    try:
        provider = send_email(to, subject, html, text)
        print(f"📧 PIN email sent to {to} via {provider}")
        return provider
    except EmailNotConfiguredError as e:
        print(f"⚠️  EMAIL NOT CONFIGURED — {e}")
        print(f"   PIN for {to}: {pin}  (tier={tier})")
        return None
    except Exception as e:
        print(f"❌ Failed to send PIN email to {to}: {e}")
        print(f"   PIN for {to}: {pin}  (tier={tier})  — saved to DB")
        return None


def send_owner_notice(subject: str, body: str) -> Optional[str]:
    """Tell the owner something happened (a PIN was used, a build was downloaded). Goes to PROSPER_OWNER_EMAIL; never raises."""
    to = os.getenv("PROSPER_OWNER_EMAIL", "")
    if not to:
        print(f"⚠️  PROSPER_OWNER_EMAIL not set; owner notice not sent: {subject}")
        return None
    try:
        esc = body.replace("&", "&amp;").replace("<", "&lt;")
        return send_email(to, subject, "<pre style='font:14px/1.5 monospace'>" + esc + "</pre>", body)
    except Exception as e:                                                       # a failing mail provider must never break the customer's request
        print(f"⚠️  owner notice failed ({e}): {subject}")
        return None


def send_subscription_event_email(
    to: str,
    subject: str,
    body_html: str,
) -> Optional[str]:
    """Send a subscription lifecycle notification email."""
    text = body_html  # simple fallback — HTML tags visible in plain text
    html = _event_html(subject, body_html)
    try:
        provider = send_email(to, subject, html, text)
        print(f"📧 Subscription event email sent to {to} via {provider}")
        return provider
    except EmailNotConfiguredError:
        print(f"⚠️  Email not configured — skipping subscription event email to {to}")
        return None
    except Exception as e:
        print(f"❌ Failed to send subscription event email to {to}: {e}")
        return None
