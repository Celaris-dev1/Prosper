#!/usr/bin/env python3
"""Simulate the whole licence chain on one machine, for testing the setup page without a real purchase.

    python scripts/sim_license.py [--home DIR] [--port 8100]

Makes a throwaway signing key and a test PIN under DIR (default: a new temp folder, never inside the repository), starts a local activation
service, and prints the environment to start the backend with. The backend must be a non-release build (release builds ignore the test public
key on purpose). Nothing here touches the real signing key or real customers.
"""
import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--home"); ap.add_argument("--port", type=int, default=8100)
    a = ap.parse_args()
    home = Path(a.home or tempfile.mkdtemp(prefix="prosper-sim-")).resolve()
    if ROOT.parent.parent in home.parents:
        raise SystemExit("choose a folder outside the repository")
    home.mkdir(parents=True, exist_ok=True)
    os.environ["HOME"] = str(home); os.environ["USERPROFILE"] = str(home)       # licence state lives under the home folder

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = home / "sim-private.pem"
    priv.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())); priv.chmod(0o600)
    pub = home / "sim-public.pem"
    pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

    from core import pin_generator as pins
    pin = pins.record_pin("solo", "sim@example.com", "cs_sim_" + os.urandom(4).hex())
    print(f"HOME={home}\nPROSPER_LICENSE_PUBLIC_KEY=\"$(cat {pub})\"\nPROSPER_ACTIVATION_SERVER_URL=http://127.0.0.1:{a.port}\nTEST_PIN={pin}", flush=True)

    import uvicorn
    from core.activation_server import create_app
    uvicorn.run(create_app(priv.read_bytes()), host="127.0.0.1", port=a.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
