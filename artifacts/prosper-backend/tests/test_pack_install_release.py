"""The pack installer in a release build: the user's tier comes from the real licence, and only the shipped key can vouch for a paid pack."""
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from conductor.packs import signing
from conductor.packs.install import install, resolve_tier
from tests.test_pack_install import env, make  # noqa: F401  (the same pack builder and sandbox as the plain installer tests)

PAID = {"price_usd": 29, "tier": "pro", "sku": "pack-demo"}


@pytest.fixture(scope="module")
def owner():
    return signing.keygen()


@pytest.fixture
def lic(monkeypatch, tmp_path):
    """A licence folder and key file in temp locations; helpers to go release and to hold a licence of a given tier."""
    from core import license_verifier as v, release
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_PACK_PUBLIC_KEY", "PROSPER_LICENSE_PUBLIC_KEY"):
        monkeypatch.delenv(var, raising=False)
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    (tmp_path / "pub.pem").write_bytes(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(v, "KEY_FILE", tmp_path / "pub.pem")
    monkeypatch.setattr(v, "get_license_dir", lambda: str(tmp_path / "lic")); monkeypatch.setattr(v, "_current_machine_id", lambda: "m")

    class L:
        def release(self): (tmp_path / "RELEASE").write_text("x")
        def hold(self, tier): v.save_license(jwt.encode({"customer": "A", "tier": tier, "machine_id": "m", "exp": int(time.time()) + 999}, priv, algorithm="RS256"))
    return L()


def test_the_installer_uses_the_licence_tier_by_default(tmp_path, env, owner, lic, monkeypatch):
    monkeypatch.setattr(signing, "EMBEDDED_PUBLIC", tmp_path / "embedded.pem"); (tmp_path / "embedded.pem").write_bytes(owner[1])
    src = make(tmp_path, store_terms=PAID, priv=owner[0])
    assert resolve_tier(None) == "free" and not install(src, dest_root=env)["ok"]                          # no licence: free
    lic.hold("pro"); assert resolve_tier(None) == "pro" and install(src, dest_root=env)["ok"]               # a pro licence: the pro pack installs


def test_a_release_build_cannot_be_talked_into_a_higher_tier_than_the_licence(tmp_path, env, owner, lic, monkeypatch):
    monkeypatch.setattr(signing, "EMBEDDED_PUBLIC", tmp_path / "embedded.pem"); (tmp_path / "embedded.pem").write_bytes(owner[1])
    src = make(tmp_path, store_terms=PAID, priv=owner[0])
    assert install(src, user_tier="pro", dest_root=env)["ok"], "a developer build may ask for any tier (tests, vendors)"
    lic.release(); r = install(make(tmp_path, name="other", store_terms=PAID, priv=owner[0]), user_tier="pro", dest_root=env)
    assert not r["ok"] and r["stage"] == "entitlement", r
    lic.hold("studio"); assert resolve_tier("pro") == "pro", "asking for LESS than the licence is fine"
    lic.hold("free"); assert resolve_tier("studio") == "free"


def test_a_release_build_trusts_only_the_shipped_pack_key(tmp_path, env, owner, lic, monkeypatch):
    mine = signing.keygen()                                                   # a customer's own key pair
    monkeypatch.setattr(signing, "EMBEDDED_PUBLIC", tmp_path / "embedded.pem"); (tmp_path / "embedded.pem").write_bytes(owner[1])
    forged = make(tmp_path, name="forged", store_terms=PAID, priv=mine[0])
    lic.hold("studio")
    # developer build: an explicit key, or the env var, decides: that is what vendors and tests rely on
    assert install(forged, public_key=mine[1], dest_root=env)["ok"]
    monkeypatch.setenv("PROSPER_PACK_PUBLIC_KEY", mine[1].decode())
    assert signing.load_public() == mine[1]
    # release build: the env var and the flag are ignored; only the embedded key counts, so a pack signed by anyone else is refused
    lic.release()
    assert signing.load_public() == owner[1] and signing.load_public(mine[1]) == owner[1]
    r = install(make(tmp_path, name="forged2", store_terms=PAID, priv=mine[0]), public_key=mine[1], dest_root=env)
    assert not r["ok"] and r["stage"] == "signature", r
    assert install(make(tmp_path, name="genuine", store_terms=PAID, priv=owner[0]), dest_root=env)["ok"]


def test_a_release_build_with_no_shipped_key_refuses_paid_packs(tmp_path, env, owner, lic, monkeypatch):
    monkeypatch.setattr(signing, "EMBEDDED_PUBLIC", tmp_path / "missing.pem")
    lic.release(); lic.hold("studio")
    r = install(make(tmp_path, store_terms=PAID, priv=owner[0]), public_key=owner[1], dest_root=env)
    assert not r["ok"] and "no public key" in r["reason"], r
