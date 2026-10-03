#!/usr/bin/env python3
"""Run the activation service on the owner's server:  PROSPER_LICENSE_PRIVATE_KEY_PATH=/secure/key.pem python scripts/run_activation_server.py [--port 8100]

Put it behind HTTPS (a reverse proxy) at the address customers' installations use as PROSPER_ACTIVATION_SERVER_URL. Never run it on a customer machine."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn  # noqa: E402

from core.activation_server import create_app  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=8100)
    a = ap.parse_args()
    uvicorn.run(create_app(), host=a.host, port=a.port)
