"""Pay -> PIN -> activate -> use -> revoke, with every real component and nothing stubbed in the licence logic:
the PIN store, the activation service (over real HTTP), the client's activation route, the verifier, the licence gate, the installer."""
import asyncio
import socket
import threading
import time

import pytest
import uvicorn
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient

from conductor.packs import signing
from conductor.packs.install import install
from tests.test_pack_install import env as pack_env, make  # noqa: F401


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


@pytest.fixture
def world(monkeypatch, tmp_path):
    from core import activation_server, license_gate as lg, license_verifier as v, pin_generator as pins, release
    from routes import activation as act
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_LICENSE_HS256_SECRET", "PROSPER_LICENSE_PUBLIC_KEY", "PROSPER_PACK_PUBLIC_KEY"):
        monkeypatch.delenv(var, raising=False)
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    (tmp_path / "pub.pem").write_bytes(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    (tmp_path / "RELEASE").write_text("x")
    # the owner's PIN store and the customer's licence folder are different machines in life; two folders here
    owner_dir, cust_dir = tmp_path / "owner", tmp_path / "cust"
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(v, "KEY_FILE", tmp_path / "pub.pem")
    machine = {"id": "machine-1"}; monkeypatch.setattr(v, "_current_machine_id", lambda: machine["id"])
    folder = {"dir": owner_dir}; monkeypatch.setattr(v, "get_license_dir", lambda: str(cust_dir)); monkeypatch.setattr(pins, "get_license_dir", lambda: str(owner_dir))
    for d in (owner_dir, cust_dir): d.mkdir()
    port = free_port(); server = uvicorn.Server(uvicorn.Config(activation_server.create_app(priv), host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        try: socket.create_connection(("127.0.0.1", port), 0.1).close(); break
        except OSError: time.sleep(0.05)
    url = f"http://127.0.0.1:{port}"
    monkeypatch.setattr(act, "ACTIVATION_SERVER_URL", url); monkeypatch.setattr(v, "_ACTIVATION_SERVER_URL", url); monkeypatch.setattr(act, "LICENSE_PATH", tmp_path / "license.json")
    app = FastAPI(); app.include_router(act.router, prefix="/activation")
    @app.get("/api/builds")
    def builds(): return PlainTextResponse("builds")
    app.add_middleware(lg.LicenseGate, ttl=0, check=lg._default_check, bypass=release.license_bypass_active)
    lg.invalidate()
    yield {"client": TestClient(app), "pins": pins, "v": v, "machine": machine, "url": url, "server": server}
    server.should_exit = True; lg.invalidate()


_n = [0]


def buy(w, plan="solo", email="ada@example.com", sub=None):
    _n[0] += 1                                          # every purchase is its own Stripe subscription
    return w["pins"].record_pin(plan, email, f"cs_test_{_n[0]}", f"cus_{_n[0]}", sub or f"sub_{_n[0]}", 4900)


def test_no_licence_no_api_then_pay_activate_and_everything_opens(world):
    c, v = world["client"], world["v"]
    assert c.get("/api/builds").status_code == 402 and v.current_tier() == "free"
    pin = buy(world)
    r = c.post("/activation/activate", json={"pin": pin.lower()})
    assert r.status_code == 200 and r.json()["tier"] == "pro", r.text                  # a solo plan is the pro store tier
    assert c.get("/api/builds").status_code == 200 and v.current_tier() == "pro"
    assert c.get("/activation/status").json()["active"] is True


def test_every_plan_checkout_sells_unlocks_a_paid_tier(world):
    from core import pin_generator as pins
    for plan in pins.TIER_SEATS:
        assert world["v"].normalise_tier(plan) in ("pro", "studio"), f"a customer who bought {plan!r} would be treated as free"


def test_the_licence_decides_which_paid_packs_install(world, tmp_path, pack_env):
    owner = signing.keygen()
    import conductor.packs.signing as sg
    sg.EMBEDDED_PUBLIC = tmp_path / "embedded.pem"; (tmp_path / "embedded.pem").write_bytes(owner[1])
    pro_pack = make(tmp_path, name="propack", store_terms={"price_usd": 19, "tier": "pro"}, priv=owner[0])
    studio_pack = make(tmp_path, name="studiopack", store_terms={"price_usd": 99, "tier": "studio"}, priv=owner[0])
    assert not install(pro_pack, dest_root=pack_env)["ok"]                              # not activated yet
    world["client"].post("/activation/activate", json={"pin": buy(world, "solo")})
    assert install(pro_pack, dest_root=pack_env)["ok"], "a solo licence installs pro packs"
    assert install(studio_pack, dest_root=pack_env)["stage"] == "entitlement", "...but not studio packs"
    world["client"].delete("/activation/deactivate")
    world["client"].post("/activation/activate", json={"pin": buy(world, "studio")})
    assert install(studio_pack, dest_root=pack_env)["ok"]


def test_seats_are_enforced_and_freed(world):
    c, m = world["client"], world["machine"]
    pin = buy(world, "solo")                                                            # one seat
    assert c.post("/activation/activate", json={"pin": pin}).status_code == 200
    assert c.post("/activation/activate", json={"pin": pin}).status_code == 200, "the same machine can activate again"
    world["v"]._delete_license(); m["id"] = "machine-2"
    r = c.post("/activation/activate", json={"pin": pin})
    assert r.status_code == 403 and "seat" in r.json()["detail"], r.text
    import httpx
    assert httpx.post(world["url"] + "/deactivate", json={"pin": pin, "machine_id": "machine-1"}).json()["freed"] is True
    assert c.post("/activation/activate", json={"pin": pin}).status_code == 200
    team = buy(world, "team"); world["v"]._delete_license()
    for i in range(5):
        m["id"] = f"t{i}"; assert c.post("/activation/activate", json={"pin": team}).status_code == 200, i
    m["id"] = "t5"; assert c.post("/activation/activate", json={"pin": team}).status_code == 403


def test_unknown_revoked_and_unpaid_pins_are_refused(world):
    c, pins = world["client"], world["pins"]
    assert c.post("/activation/activate", json={"pin": "AAAA-BBBB-CCCC"}).status_code == 404
    revoked = buy(world); pins.revoke_pin(revoked); assert c.post("/activation/activate", json={"pin": revoked}).status_code == 403
    unpaid = buy(world, sub="sub_unpaid"); pins.flag_pin_payment_failed("sub_unpaid"); r = c.post("/activation/activate", json={"pin": unpaid})
    assert r.status_code == 403 and ("revoked" in r.json()["detail"] or "payment" in r.json()["detail"])
    assert world["v"].current_tier() == "free" and c.get("/api/builds").status_code == 402


def run_recheck(seconds=2.0):
    async def go():
        try:
            await asyncio.wait_for(world_recheck(), seconds)
        except asyncio.TimeoutError:
            pass
    from core import license_verifier as v
    world_recheck = v.periodic_recheck
    asyncio.run(go())


def test_revocation_works_during_the_grace_period_then_locks_the_api(world, monkeypatch):
    c, v = world["client"], world["v"]
    pin = buy(world); assert c.post("/activation/activate", json={"pin": pin}).status_code == 200
    monkeypatch.setattr(v, "_RECHECK_INTERVAL_HOURS", 0)
    run_recheck(); assert v._load_state().get("last_ok"), "a good licence verifies cleanly"
    world["pins"].revoke_pin(pin)
    run_recheck(); st = v._load_state(); assert st.get("revoked_since"), "the server's revocation is recorded"
    assert c.get("/api/builds").status_code == 200, "still inside the grace period"
    v._save_state({"revoked_since": time.time() - 8 * 86400})
    assert c.get("/api/builds").status_code == 402 and v.current_tier() == "free", "grace over: locked"


def test_a_server_that_stays_unreachable_locks_after_the_grace_period_but_not_before(world, monkeypatch):
    c, v = world["client"], world["v"]
    assert c.post("/activation/activate", json={"pin": buy(world)}).status_code == 200
    monkeypatch.setattr(v, "_RECHECK_INTERVAL_HOURS", 0); monkeypatch.setattr(v, "_ACTIVATION_SERVER_URL", "http://127.0.0.1:9")
    run_recheck(1.0); assert c.get("/api/builds").status_code == 200, "a day of server trouble must not lock a paying customer"
    v._save_state({"grace_start": time.time() - 9 * 86400})
    run_recheck(1.0); assert c.get("/api/builds").status_code == 402, "after the grace period the licence is locked"


def test_a_payment_failure_is_reported_as_invalid_so_the_client_starts_its_grace_clock(world):
    import httpx
    c = world["client"]; pin = buy(world, sub="sub_pf"); r = c.post("/activation/activate", json={"pin": pin}); token = r.json().get("token") or world["v"]._load_token()
    assert httpx.post(world["url"] + "/verify", json={"token": token}).json()["valid"] is True
    world["pins"].flag_pin_payment_failed("sub_pf")
    out = httpx.post(world["url"] + "/verify", json={"token": token}).json()
    assert out["valid"] is False and out["revoked"] is False and out["reason"] == "payment failed"
    world["pins"].unflag_pin_payment_failed("sub_pf"); assert httpx.post(world["url"] + "/verify", json={"token": token}).json()["valid"] is True
    assert httpx.post(world["url"] + "/verify", json={"token": "garbage"}).json()["valid"] is False
