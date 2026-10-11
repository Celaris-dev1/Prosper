"""The owner's server: one web app for everything a customer touches before they own Prosper.

  uvicorn licence_service:app --host 127.0.0.1 --port 8800        (run from the scripts/ folder; the setup script does this under systemd)

It joins, in one process:
  the activation service      /activate /verify /deactivate /download /dl/... /donate /health   (core/activation_server.py)
  the buy page                /buy
  card payments (Paystack)    /payments/paystack/...
  bank-transfer payments      /payments/bank/...   and the loop that reads the bank's "money received" emails

It is not the Prosper product. The product never runs this file, and the customer build leaves it out.
"""
from __future__ import annotations

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.responses import FileResponse, PlainTextResponse  # noqa: E402

from core import activation_server, bank_transfer  # noqa: E402
from routes import bank_payments, buy_page, paystack_payments  # noqa: E402

_ICON = Path(__file__).resolve().parents[1] / "prosper-ui-src" / "artifacts" / "prosper-ui" / "public" / "favicon.svg"


@asynccontextmanager
async def _life(app):
    task = asyncio.create_task(bank_transfer.poll_forever()) if bank_transfer.mailbox_configured() else None
    try:
        yield
    finally:
        if task:
            task.cancel()


def create_app():
    app = activation_server.create_app()
    app.router.lifespan_context = _life
    for r in (buy_page.router, paystack_payments.router, bank_payments.router):
        app.include_router(r)

    @app.get("/favicon.svg", include_in_schema=False)
    def favicon():
        return FileResponse(_ICON, media_type="image/svg+xml") if _ICON.is_file() else PlainTextResponse("", status_code=404)

    @app.get("/public-key.pem", include_in_schema=False)
    def public_key():
        # The public half of the licence signing key. Not secret; release builds embed it.
        from cryptography.hazmat.primitives import serialization
        path = os.environ.get("PROSPER_LICENSE_PRIVATE_KEY_PATH", "")
        if not path or not Path(path).is_file():
            return PlainTextResponse("", status_code=404)
        pub = serialization.load_pem_private_key(Path(path).read_bytes(), None).public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        return PlainTextResponse(pub.decode(), media_type="application/x-pem-file")

    @app.get("/", include_in_schema=False)
    def root():
        return PlainTextResponse("Prosper licence service. Buy: /buy")

    return app


app = create_app()
