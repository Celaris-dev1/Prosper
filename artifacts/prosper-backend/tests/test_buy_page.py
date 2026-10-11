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
    for tier, seats in (("solo", 1), ("team", 5), ("studio", 20), ("agency", 100)):
        assert f'["{tier}"' in html and f'{seats} seat' in html and pins.TIER_SEATS[tier] == seats
