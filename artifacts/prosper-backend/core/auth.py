"""
Prosper Auth - Shared Secret Verification.

Re-reads PROSPER_SECRET_KEY from the environment on every call so /secure
rotate_secret can hot-update it without restarting the process.
"""
import hmac
import os

from fastapi import Header, HTTPException


def _current_secret() -> str:
    return os.getenv("PROSPER_SECRET_KEY", "CHANGE_ME_IN_ENV")


def verify_secret(x_prosper_secret: str = Header(...)):
    expected = _current_secret()
    # Constant-time comparison to avoid timing side-channels.
    if not hmac.compare_digest(x_prosper_secret or "", expected):
        raise HTTPException(status_code=401, detail="Invalid X-Prosper-Secret.")
    return True
