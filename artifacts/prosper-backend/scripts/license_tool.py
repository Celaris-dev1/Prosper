#!/usr/bin/env python3
"""Owner tool for Prosper licences: make the signing key pair, issue a licence token, check one.

    python scripts/license_tool.py keygen --private ~/secrets/prosper_license_private.pem     # once, ever
    python scripts/license_tool.py issue  --private ~/secrets/prosper_license_private.pem --customer "Ada" --tier pro [--machine ID] [--days 365]
    python scripts/license_tool.py verify TOKEN [--public core/license_public_key.pem]

``keygen`` writes the PUBLIC key to core/license_public_key.pem (commit that: every release build trusts only it) and the PRIVATE key to
the path you give. It refuses a path inside this repository: the private key signs every licence and must never be committed or shipped.
Tiers are free | pro | studio, the same ones the pack store uses.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.license_verifier import KEY_FILE, TIERS  # noqa: E402


def keygen(private: Path, public: Path = KEY_FILE, bits: int = 3072) -> None:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    private = private.expanduser().resolve()
    if ROOT.parent.parent in private.parents or ROOT in private.parents:
        raise SystemExit(f"refusing to write the private key inside the repository ({private}): put it somewhere private")
    if private.exists():
        raise SystemExit(f"{private} already exists: refusing to overwrite a signing key")
    key = rsa.generate_private_key(public_exponent=65537, key_size=bits)
    private.parent.mkdir(parents=True, exist_ok=True)
    private.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    private.chmod(0o600)
    public.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    print(f"private key: {private}  (keep it secret, back it up)\npublic key:  {public}  (commit this)")


def issue(private_pem: bytes, customer: str, tier: str = "free", seats: int = 1, machine: str = "", days: int = 365, extra: dict | None = None) -> str:
    import jwt
    if tier not in TIERS:
        raise ValueError(f"tier must be one of {TIERS}")
    now = int(time.time())
    claims = {"customer": customer, "tier": tier, "seats": int(seats), "iat": now, "exp": now + int(days * 86400), **(extra or {})}
    if machine:
        claims["machine_id"] = machine
    return jwt.encode(claims, private_pem, algorithm="RS256")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keygen"); k.add_argument("--private", required=True); k.add_argument("--public", default=str(KEY_FILE))
    i = sub.add_parser("issue"); i.add_argument("--private", required=True); i.add_argument("--customer", required=True); i.add_argument("--tier", default="free")
    i.add_argument("--seats", type=int, default=1); i.add_argument("--machine", default=""); i.add_argument("--days", type=int, default=365)
    v = sub.add_parser("verify"); v.add_argument("token"); v.add_argument("--public", default=str(KEY_FILE))
    a = ap.parse_args(argv)
    if a.cmd == "keygen":
        keygen(Path(a.private), Path(a.public))
    elif a.cmd == "issue":
        print(issue(Path(a.private).expanduser().read_bytes(), a.customer, a.tier, a.seats, a.machine, a.days))
    else:
        import jwt
        claims = jwt.decode(a.token, Path(a.public).read_text(), algorithms=["RS256"], options={"require": ["exp"]})
        print(claims)
    return 0


if __name__ == "__main__":
    sys.exit(main())
