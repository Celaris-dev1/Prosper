"""Pay by bank transfer (for an owner without a card processor). See core/bank_transfer.py for how payments are matched and why a forged alert fails.

  GET  /payments/bank/info                     plans, prices, where to send money
  POST /payments/bank/order {tier,email,term,renew_pin}   -> the exact amount to send
  GET  /payments/bank/order/{id}               status of one order (never returns the PIN: that goes to the customer's email)
  GET  /payments/bank/orders                   admin: all orders + unmatched deposits
  POST /payments/bank/orders/{id}/confirm      admin: approve an order by hand
  POST /payments/bank/poll                     admin: read the mailbox now

The admin routes need X-Prosper-Secret and refuse when PROSPER_SECRET_KEY is unset (the older /payments/pins check fails open; this one must not).
"""
from __future__ import annotations

import hmac
import os

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from core import bank_transfer as bank

router = APIRouter(prefix="/payments/bank", tags=["3.10. Bank-transfer payments"])


def _admin(request: Request) -> None:
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    if not secret:
        raise HTTPException(503, "PROSPER_SECRET_KEY is not set; admin routes are disabled.")
    if not hmac.compare_digest(request.headers.get("X-Prosper-Secret", ""), secret):
        raise HTTPException(401, "Unauthorized")


class OrderRequest(BaseModel):
    tier: str
    email: str
    term: str = "month"
    renew_pin: str = ""


def _public(o: dict) -> dict:
    return {"id": o["id"], "status": o["status"], "tier": o["tier"], "term": o["term"], "amount_usd": f"{o['amount_cents'] / 100:.2f}", "expires_at": o["expires_at"]}


@router.get("/info")
def info():
    acct = bank.account_details()
    return {"configured": bool(acct["account_number"] and acct["ach_routing"]), "account": acct,
            "plans": {t: {"month_usd": p, "year_usd": p * bank.TERMS["year"][1]} for t, p in bank.PRICES_USD.items()},
            "how": "Open an order, then send EXACTLY the amount shown (the cents identify your payment). Your PIN is emailed within minutes of the money arriving."}


@router.post("/order")
def order(body: OrderRequest):
    if not bank.account_details()["account_number"]:
        raise HTTPException(503, "Bank transfer is not set up on this server yet.")
    try:
        o = bank.create_order(body.tier, body.email, body.term, body.renew_pin)
    except bank.BankError as e:
        raise HTTPException(400, str(e))
    return {**_public(o), "pay_to": bank.account_details(),
            "note": f"Send exactly ${o['amount_cents'] / 100:.2f} USD. Do not round the amount. The order is open until it expires."}


@router.get("/order/{oid}")
def order_status(oid: str):
    o = bank.get_order(oid)
    if o is None:
        raise HTTPException(404, "Order not found")
    return _public(o)


@router.get("/orders")
def orders(request: Request):
    _admin(request)
    return bank.list_orders()


@router.post("/orders/{oid}/confirm")
def confirm(oid: str, request: Request):
    _admin(request)
    try:
        return _public(bank.confirm_order(oid))
    except bank.BankError as e:
        raise HTTPException(404, str(e))


@router.post("/poll")
def poll(request: Request):
    _admin(request)
    try:
        return {"results": bank.poll_inbox()}
    except bank.BankError as e:
        raise HTTPException(503, str(e))
