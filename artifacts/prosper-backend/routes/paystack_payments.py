"""Card payments through Paystack. See core/paystack_payments.py.

  GET  /payments/paystack/info                  is card payment on, and the plan prices in dollars and naira
  POST /payments/paystack/checkout {tier,email,term,renew_pin}   -> {url} to send the customer to
  POST /payments/paystack/webhook               Paystack calls this (signed); issues the PIN
  GET  /payments/paystack/return                the page the customer lands on after paying
"""
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from core import paystack_payments as ps

router = APIRouter(prefix="/payments/paystack", tags=["3.11. Card payments (Paystack)"])


class CheckoutRequest(BaseModel):
    tier: str
    email: str
    term: str = "month"
    renew_pin: str = ""


@router.get("/info")
def info():
    on = ps.configured()
    return {"configured": on, "currency": ps.currency(), "usd_ngn": ps._rate() if on else None,
            "plans": {t: {term: {"usd": ps.price_usd_cents(t, term) / 100, "charge": ps.price_kobo(t, term) / 100 if on else None} for term in ps.TERMS} for t in ps.PRICES_USD}}


@router.post("/checkout")
def checkout(body: CheckoutRequest):
    try:
        return ps.start_checkout(body.tier, body.email, body.term, body.renew_pin)
    except ps.PaystackError as e:
        raise HTTPException(503 if "not set up" in str(e) else 400, str(e))


@router.post("/webhook")
async def webhook(request: Request):
    raw = await request.body()
    if not ps.signature_ok(raw, request.headers.get("x-paystack-signature", "")):
        raise HTTPException(401, "Bad signature")
    try:
        event = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "Bad body")
    if event.get("event") == "charge.success":
        ref = (event.get("data") or {}).get("reference", "")
        if ref:
            try:
                return ps.fulfil(ref)
            except ps.PaystackError as e:
                raise HTTPException(502, str(e))       # a non-2xx makes Paystack retry later
    return {"status": "ignored"}


@router.get("/return", response_class=HTMLResponse)
def back():
    return HTMLResponse("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Payment received</title>"
                        "<body style='font:16px system-ui;max-width:32rem;margin:15vh auto;padding:0 1rem'><h1>Thank you</h1>"
                        "<p>Your Prosper PIN is on its way to the email you gave. It usually arrives within a minute. Check spam if it does not.</p>")
