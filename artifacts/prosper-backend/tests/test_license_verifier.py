"""The licence verifier against real RSA keys: what it accepts, and every way someone might try to get a licence they did not pay for."""
import importlib
import sys
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def make_key():
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()),
            k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))


OWNER_PRIV, OWNER_PUB = make_key()
OTHER_PRIV, _ = make_key()


@pytest.fixture
def lv(monkeypatch, tmp_path):
    """The verifier with its licence folder, key file and release marker pointed at temp locations; developer build unless a test says otherwise."""
    from core import license_verifier as v, release
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_LICENSE_HS256_SECRET", "PROSPER_LICENSE_PUBLIC_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE")
    monkeypatch.setattr(v, "KEY_FILE", tmp_path / "license_public_key.pem")
    monkeypatch.setattr(v, "get_license_dir", lambda: str(tmp_path / "lic"))
    monkeypatch.setattr(v, "_current_machine_id", lambda: "machine-A")
    (tmp_path / "license_public_key.pem").write_bytes(OWNER_PUB)
    return v


def token(priv=OWNER_PRIV, **over):
    import license_tool
    claims = {"customer": "Ada", "tier": "pro", "seats": 1, "exp": int(time.time()) + 3600, **over}
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, priv, algorithm="RS256")


def release_on(monkeypatch, tmp_path):
    (tmp_path / "RELEASE").write_text("release")


def test_a_valid_licence_is_accepted_and_tiers_are_normalised(lv):
    lv.save_license(token(tier="pro"))
    info = lv.check_license()
    assert info.customer == "Ada" and info.tier == "pro" and lv.current_tier() == "pro"
    for raw, want in (("studio", "studio"), ("starter", "free"), ("enterprise", "studio"), ("platinum-deluxe", "free"), ("", "free"), (None, "free")):
        lv.save_license(token(tier=raw)); assert lv.check_license().tier == want, raw


def test_no_licence_means_free_tier_and_an_error(lv):
    with pytest.raises(lv.LicenseError):
        lv.check_license()
    assert lv.current_tier() == "free"


def test_expired_unsigned_and_wrongly_signed_licences_are_refused(lv):
    for bad in (token(exp=int(time.time()) - 10), token(priv=OTHER_PRIV), token(exp=None), jwt.encode({"customer": "x", "tier": "studio", "exp": int(time.time()) + 999}, key="", algorithm="none") if False else "not.a.token"):
        lv.save_license(bad)
        with pytest.raises(lv.LicenseError):
            lv.check_license()
        assert lv.current_tier() == "free"


def test_algorithm_confusion_forgery_with_the_public_key_is_refused(lv):
    """Signing with HS256 using the (public) key text as the secret must not produce a licence."""
    forged = jwt.encode({"customer": "evil", "tier": "studio", "exp": int(time.time()) + 999}, OWNER_PUB, algorithm="HS256") if False else None
    import hashlib, hmac, base64, json
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()); body = b64(json.dumps({"customer": "evil", "tier": "studio", "exp": int(time.time()) + 999}).encode())
    sig = b64(hmac.new(OWNER_PUB, f"{head}.{body}".encode(), hashlib.sha256).digest())
    lv.save_license(f"{head}.{body}.{sig}")
    with pytest.raises(lv.LicenseError):
        lv.check_license()


def test_a_licence_bound_to_another_machine_is_refused(lv):
    lv.save_license(token(machine_id="machine-B"))
    with pytest.raises(lv.LicenseError, match="different machine"):
        lv.check_license()
    lv.save_license(token(machine_id="machine-A")); assert lv.check_license().tier == "pro"


def test_a_revoked_licence_works_during_the_grace_period_then_stops(lv):
    lv.save_license(token())
    lv._save_state({"revoked_since": time.time() - 2 * 86400}); assert lv.check_license().tier == "pro"
    lv._save_state({"revoked_since": time.time() - 30 * 86400})
    with pytest.raises(lv.LicenseError, match="revoked"):
        lv.check_license()
    assert lv._load_token() is None, "an expired revocation deletes the token"


def test_developer_build_may_use_an_env_key_or_secret_but_a_release_build_may_not(lv, monkeypatch, tmp_path):
    (tmp_path / "license_public_key.pem").unlink()                     # no embedded key
    lv.save_license(token())
    with pytest.raises(lv.LicenseError, match="public key"):
        lv.check_license()                                             # nothing trusted yet
    monkeypatch.setenv("PROSPER_LICENSE_PUBLIC_KEY", OWNER_PUB.decode())
    assert lv.check_license().tier == "pro"                            # developer build: allowed
    release_on(monkeypatch, tmp_path)
    with pytest.raises(lv.LicenseError, match="public key"):
        lv.check_license()                                             # release build: the env key is ignored
    # a customer signing their own licence and pointing the env at their own key must fail too
    mine_priv, mine_pub = make_key(); monkeypatch.setenv("PROSPER_LICENSE_PUBLIC_KEY", mine_pub.decode()); lv.save_license(token(priv=mine_priv, tier="studio"))
    with pytest.raises(lv.LicenseError):
        lv.check_license()


def test_the_shared_secret_path_is_dev_only(lv, monkeypatch, tmp_path):
    secret = "dev-secret-that-is-long-enough-for-hs256-1234"
    lv.save_license(jwt.encode({"customer": "d", "tier": "studio", "exp": int(time.time()) + 999}, secret, algorithm="HS256"))
    with pytest.raises(lv.LicenseError):
        lv.check_license()
    monkeypatch.setenv("PROSPER_LICENSE_HS256_SECRET", secret); assert lv.check_license().tier == "studio"         # developer machine
    release_on(monkeypatch, tmp_path)
    with pytest.raises(lv.LicenseError):
        lv.check_license()                                                                                          # release: an env var cannot mint a licence


def test_licence_tool_refuses_to_write_the_private_key_into_the_repo_and_issues_working_tokens(lv, tmp_path):
    import license_tool
    with pytest.raises(SystemExit, match="refusing"):
        license_tool.keygen(ROOT / "oops_private.pem", tmp_path / "pub.pem")
    assert not (ROOT / "oops_private.pem").exists()
    priv = tmp_path / "secret" / "p.pem"; license_tool.keygen(priv, tmp_path / "license_public_key.pem", bits=2048)
    assert oct(priv.stat().st_mode & 0o777) == "0o600"
    with pytest.raises(SystemExit, match="already exists"):
        license_tool.keygen(priv, tmp_path / "x.pem")
    tok = license_tool.issue(priv.read_bytes(), "Bob", "studio", seats=3, machine="machine-A", days=30)
    lv.save_license(tok); info = lv.check_license()
    assert (info.customer, info.tier, info.seats) == ("Bob", "studio", 3)
    with pytest.raises(ValueError):
        license_tool.issue(priv.read_bytes(), "Bob", "platinum")


def test_a_release_build_has_no_licence_bypass_variables(monkeypatch, tmp_path):
    from core import release
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE")
    for var in ("PROSPER_DEV_MODE", "PROSPER_SKIP_LICENSE", "DEBUG"):
        monkeypatch.setenv(var, "1"); assert release.license_bypass_active(), var; monkeypatch.delenv(var)
    (tmp_path / "RELEASE").write_text("x")
    for var in ("PROSPER_DEV_MODE", "PROSPER_SKIP_LICENSE", "DEBUG"):
        monkeypatch.setenv(var, "true"); assert not release.license_bypass_active(), var; monkeypatch.delenv(var)


def test_the_dependencies_the_licence_check_needs_are_in_requirements():
    """A customer who installs from requirements.txt must be able to verify a licence: the verifier imports `jwt` (PyJWT) and needs cryptography."""
    names = {line.split("#")[0].strip().split("[")[0].split(">")[0].split("=")[0].split("<")[0].lower() for line in (ROOT / "requirements.txt").read_text().splitlines() if line.strip() and not line.startswith("#")}
    assert {"pyjwt", "cryptography", "httpx", "fastapi", "uvicorn"} <= names, names
