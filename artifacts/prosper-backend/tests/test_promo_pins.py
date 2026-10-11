"""The two free PINs: a lifetime PIN per applicant, and a shared launch code for the first N people with a fixed free term."""
import time

import pytest
from fastapi.testclient import TestClient

from core import activation_server, pin_generator as pins
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

DAY = 86400


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setattr(pins, "get_license_dir", lambda: str(tmp_path))
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    clock = {"t": time.time()}
    app = activation_server.create_app(priv, now=lambda: clock["t"])
    return TestClient(app), clock


def act(c, pin, machine, name=""):
    return c.post("/activate", json={"pin": pin, "machine_id": machine, "customer_name": name})


def test_lifetime_pin_is_one_per_person_and_never_expires(world):
    c, clock = world
    p = pins.issue_lifetime_pin("Ada@Example.com")
    assert pins.issue_lifetime_pin("ada@example.com") == p
    assert pins.issue_lifetime_pin("bo@example.com") != p
    assert act(c, p, "m1").status_code == 200
    clock["t"] += 5 * 365 * DAY
    assert act(c, p, "m1").status_code == 200


def test_launch_code_first_100_get_two_months(world):
    c, clock = world
    code = pins.create_launch_code(cap=3, days=60, code="launch-100")
    assert code == "LAUNCH-100"
    ok = [act(c, code, f"m{i}") for i in range(3)]
    assert all(r.status_code == 200 for r in ok)
    assert act(c, code, "m0").json()["pin"] == ok[0].json()["pin"]          # the same machine again is not a second spot
    assert pins.launch_code_status(code)["left"] == 0
    r = act(c, code, "m3")
    assert r.status_code == 403 and "launch spots" in r.json()["detail"]
    clock["t"] += 61 * DAY
    clock["t"] += 10 * DAY
    assert act(c, code, "m1").status_code == 403                              # the free term is over


def test_launch_term_runs_from_each_persons_own_start(world):
    c, clock = world
    code = pins.create_launch_code(cap=10, days=60)
    assert act(c, code, "early").status_code == 200
    clock["t"] += 50 * DAY
    assert act(c, code, "late").status_code == 200
    clock["t"] += 15 * DAY                                                    # day 65: early's term is over, late's has 45 days left
    assert act(c, code, "early").status_code == 403
    assert act(c, code, "late").status_code == 200
