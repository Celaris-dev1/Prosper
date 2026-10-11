"""The page a customer uses to buy Prosper: pick a plan, then pay by card (naira, Paystack) or by bank transfer (USD, to the owner's account).

  GET /buy     one self-contained page; it reads /payments/paystack/info and /payments/bank/info and shows only the options that are set up.

Nothing about the owner's bank is in this file. The account details come from the server's settings through /payments/bank/info.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse

from core import pin_generator as pins

router = APIRouter(tags=["3.12. Buy page"])
_PAGE = Path(__file__).with_name("buy_page.html")


@router.get("/buy", response_class=HTMLResponse)
def buy():
    return HTMLResponse(_PAGE.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})


@router.get("/launch/info")
def launch_info():
    """Public: how many launch spots are left (PROSPER_LAUNCH_CODE) and the community link (PROSPER_DISCORD_URL). Empty values mean not set."""
    st = pins.launch_code_status(os.getenv("PROSPER_LAUNCH_CODE", "").strip()) if os.getenv("PROSPER_LAUNCH_CODE", "").strip() else None
    return JSONResponse({"cap": st["cap"] if st else 0, "left": st["left"] if st else 0, "days": st["days"] if st else 0,
                         "discord": os.getenv("PROSPER_DISCORD_URL", "").strip()}, headers={"Access-Control-Allow-Origin": "*"})
