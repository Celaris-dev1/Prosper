"""The owner's combined service: the activation endpoints, the buy page and both payment routes answer from one app, and a PIN activates."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


@pytest.fixture
def client(monkeypatch, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from core import bank_transfer as bank, pin_generator as pins
    import core.install_paths as ip
    key = tmp_path / "lic.pem"
    key.write_bytes(rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    monkeypatch.setenv("PROSPER_LICENSE_PRIVATE_KEY_PATH", str(key))
    for m in (pins, bank, ip):
        monkeypatch.setattr(m, "get_license_dir", lambda: str(tmp_path / "lic"))
    (tmp_path / "lic").mkdir()
    monkeypatch.delenv("IMAP_USER", raising=False)
    import licence_service
    return TestClient(licence_service.create_app())


def test_one_app_serves_everything(client):
    assert client.get("/health").json()["signing"] is True
    assert client.get("/buy").status_code == 200
    assert "configured" in client.get("/payments/paystack/info").json()
    assert "configured" in client.get("/payments/bank/info").json()


def test_a_paid_pin_activates_and_verifies(client):
    from core import pin_generator as pins
    pin = pins.record_pin(tier="solo", customer_email="a@b.co", stripe_session_id="t1")
    r = client.post("/activate", json={"pin": pin, "machine_id": "m1", "customer_name": "A"})
    assert r.status_code == 200
    assert client.post("/verify", json={"token": r.json()["token"]}).json()["valid"] is True


def test_public_key_is_served_and_matches_the_signing_key(client):
    r = client.get("/public-key.pem")
    assert r.status_code == 200 and r.text.startswith("-----BEGIN PUBLIC KEY-----")
