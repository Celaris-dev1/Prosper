"""The buy page is served, holds no account details of its own, and its plan seats match the licence tiers."""
import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import pin_generator as pins
from routes import buy_page


def test_page_is_served_and_carries_no_bank_details():
    app = FastAPI(); app.include_router(buy_page.router)
    r = TestClient(app).get("/buy")
    assert r.status_code == 200 and "Buy Prosper" in r.text and "/payments/bank/order" in r.text and "/payments/paystack/checkout" in r.text
    assert not re.search(r"\b\d{9,}\b", r.text.replace("viewBox", ""))   # no account or routing numbers baked in


def test_seat_labels_match_the_tiers():
    html = buy_page._PAGE.read_text()
    assert '["solo","Prosper","1 seat",25]' in html and pins.TIER_SEATS["solo"] == 1


def test_launch_info_shows_spots_and_discord(monkeypatch, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from core import pin_generator as pins
    from routes import buy_page
    monkeypatch.setattr(pins, "_promo_db_path", lambda: tmp_path / "promos.json")
    monkeypatch.setenv("PROSPER_DISCORD_URL", "https://discord.gg/x")
    app = FastAPI(); app.include_router(buy_page.router)
    c = TestClient(app)
    monkeypatch.delenv("PROSPER_LAUNCH_CODE", raising=False)
    assert c.get("/launch/info").json()["cap"] == 0
    code = pins.create_launch_code(cap=100, days=60, tier="solo", code="FIRST100")
    monkeypatch.setenv("PROSPER_LAUNCH_CODE", "FIRST100")
    j = c.get("/launch/info").json()
    assert (j["cap"], j["left"], j["discord"]) == (100, 100, "https://discord.gg/x")
