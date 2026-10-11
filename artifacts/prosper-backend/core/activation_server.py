"""The activation service: turns a paid PIN into a signed licence token, and tells installations whether theirs is still good.

It runs on the OWNER's server, never on a customer's machine: it needs the licence private key (``PROSPER_LICENSE_PRIVATE_KEY_PATH``, the file
`scripts/license_tool.py keygen` wrote, kept outside the repository). The customer side is routes/activation.py (``POST /activate``) and
core/license_verifier.py (offline check plus a periodic ``/verify``).

    POST /activate   {pin, machine_id, customer_name}  -> {token, tier, plan, customer, expires}   (404 unknown PIN, 403 revoked / unpaid / seats full)
    POST /verify     {token}                           -> {valid, revoked, reason}                  (what the client's 72-hour re-check asks)
    POST /deactivate {pin, machine_id}                 -> {freed}                                   (gives a seat back)
    GET  /health

Seats: a plan allows N machines (core.pin_generator.TIER_SEATS). Activating the same machine again is harmless; the (N+1)th machine is refused
until one is deactivated. A PIN whose payment failed or that was revoked is refused, and /verify reports it so installations lock after their grace.
"""
from __future__ import annotations

import hashlib
import base64
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from core import pin_generator as pins
from core.license_verifier import normalise_tier

TOKEN_DAYS = int(os.getenv("PROSPER_LICENSE_DAYS", "366"))


def _tell_owner(subject: str, body: str) -> None:
    """Email the owner without making the customer wait for the mail provider."""
    def run():
        from core import emailer
        emailer.send_owner_notice(subject, body)
    threading.Thread(target=run, daemon=True).start()


def _mask(pin: str) -> str:
    return pin[:4] + "-****-" + pin[-4:] if len(pin) >= 9 else "****"


class _Activate(BaseModel):
    pin: str
    machine_id: str
    customer_name: str = ""


class _Verify(BaseModel):
    token: str


class _DownloadLink(BaseModel):
    pin: str
    platform: str = "linux"


class _Deactivate(BaseModel):
    pin: str
    machine_id: str


def _jti(pin: str) -> str:
    return hashlib.sha256(pin.encode()).hexdigest()[:20]


def _term_over(rec: dict, t: float) -> bool:
    """A bank-transfer licence carries paid_until; a Stripe one does not (Stripe cancels it through the webhook)."""
    from core.bank_transfer import GRACE_DAYS
    until = rec.get("paid_until")
    return bool(until) and t > float(until) + GRACE_DAYS * 86400


def create_app(private_pem: Optional[bytes] = None, now=time.time) -> FastAPI:
    import jwt
    from cryptography.hazmat.primitives import serialization

    path = os.getenv("PROSPER_LICENSE_PRIVATE_KEY_PATH", "")
    key = private_pem or (Path(path).read_bytes() if path and Path(path).is_file() else None)
    public = serialization.load_pem_private_key(key, None).public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo) if key else None
    app = FastAPI(title="Prosper activation service")
    ck_path = os.getenv("PROSPER_CONTENT_KEY_PATH", "")
    content_key_b64 = base64.b64encode(Path(ck_path).read_bytes()).decode() if ck_path and Path(ck_path).is_file() else ""

    def need_key():
        if not key:
            raise HTTPException(503, "the licence signing key is not configured (PROSPER_LICENSE_PRIVATE_KEY_PATH)")

    @app.get("/health")
    def health():
        return {"ok": True, "signing": bool(key)}

    @app.post("/activate")
    def activate(b: _Activate):
        need_key()
        pin = b.pin.strip().upper(); machine = b.machine_id.strip()
        if not pin or not machine:
            raise HTTPException(400, "pin and machine_id are required")
        if pins.is_launch_code(pin):
            status, personal = pins.redeem_launch_code(pin, machine, b.customer_name, now())
            if status == "full":
                raise HTTPException(403, "All of the launch spots have been taken.")
            pin = personal
        rec = pins.lookup_pin(pin)
        if rec is None:
            raise HTTPException(404, "PIN not found")
        if rec.get("revoked"):
            raise HTTPException(403, "This PIN was revoked. Contact support.")
        if rec.get("payment_failed"):
            raise HTTPException(403, "The last payment for this licence failed. Update your payment method, then try again.")
        if _term_over(rec, now()):
            raise HTTPException(403, "This licence's paid term has ended. Renew it (Settings → Activate License → Renew), then try again.")
        if pins.add_machine(pin, machine) == "full":
            raise HTTPException(403, f"All {rec.get('seats', 1)} seat(s) of this licence are in use. Deactivate one machine first.")
        t = int(now())
        claims = {"customer": b.customer_name or rec.get("customer_email", ""), "tier": normalise_tier(rec.get("tier")), "plan": rec.get("tier"), "seats": int(rec.get("seats") or 1),
                  "machine_id": machine, "jti": _jti(pin), "iat": t, "exp": t + TOKEN_DAYS * 86400}
        token = jwt.encode(claims, key, algorithm="RS256")
        _tell_owner(f"Prosper activated: {rec.get('customer_email') or b.customer_name or _mask(pin)}",
                    f"A PIN was just used to activate Prosper.\n\nCustomer : {rec.get('customer_email') or b.customer_name or '(unknown)'}\nPlan     : {rec.get('tier')} ({claims['seats']} seat(s))\nPIN      : {_mask(pin)}\nMachine  : {machine[:8]}…\nTime     : {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
        return {"token": token, "tier": claims["tier"], "plan": claims["plan"], "customer": claims["customer"], "expires": claims["exp"], "pin": pin, **({"content_key": content_key_b64} if content_key_b64 else {})}

    @app.post("/verify")
    def verify(b: _Verify):
        need_key()
        try:
            claims = jwt.decode(b.token, public, algorithms=["RS256"], options={"require": ["exp"]})
        except Exception as e:
            return {"valid": False, "revoked": False, "reason": f"token invalid: {e}"}
        for rec in pins.list_pins():
            if _jti(rec["pin"]) == claims.get("jti"):
                if rec.get("revoked"):
                    return {"valid": False, "revoked": True, "reason": "revoked"}
                if rec.get("payment_failed"):
                    return {"valid": False, "revoked": False, "reason": "payment failed"}
                if _term_over(rec, now()):
                    return {"valid": False, "revoked": False, "reason": "paid term ended"}
                if claims.get("machine_id") and claims["machine_id"] not in pins.machines_of(rec):
                    return {"valid": False, "revoked": False, "reason": "this machine was deactivated"}
                return {"valid": True, "revoked": False, "reason": "", **({"content_key": content_key_b64} if content_key_b64 else {})}
        return {"valid": False, "revoked": False, "reason": "unknown licence"}

    @app.post("/deactivate")
    def deactivate(b: _Deactivate):
        pin, machine = b.pin.strip().upper(), b.machine_id.strip()
        if pins.is_launch_code(pin):
            pin = pins.launch_pin_for(pin, machine) or pin
        return {"freed": pins.remove_machine(pin, machine)}

    # ---- donated builds (opt-in; see core/data_sharing.py). Stored per licence so the donor can withdraw them.
    donations_dir = Path(os.getenv("PROSPER_DONATIONS_DIR", "")) if os.getenv("PROSPER_DONATIONS_DIR") else None
    DONATE_MAX = 25 * 1024 * 1024
    last_donation: dict = {}

    def _donor(token: str, active: bool = True) -> dict:
        """The licence behind a token, or an error. A revoked, unpaid or expired licence cannot donate."""
        need_key()
        try:
            claims = jwt.decode(token, public, algorithms=["RS256"], options={"require": ["exp"]})
        except Exception as e:
            raise HTTPException(401, f"licence token invalid: {e}")
        for rec in pins.list_pins():
            if _jti(rec["pin"]) == claims.get("jti"):
                if active and (rec.get("revoked") or rec.get("payment_failed") or _term_over(rec, now())):
                    raise HTTPException(403, "This licence is not active.")
                return claims
        raise HTTPException(401, "unknown licence")

    @app.post("/donate")
    async def donate(request: Request):
        if donations_dir is None:
            raise HTTPException(404, "donations are not enabled on this server")
        raw = await request.body()
        if len(raw) > DONATE_MAX:
            raise HTTPException(413, "too large")
        try:
            b = json.loads(raw)
            claims = _donor(b["token"])
            payload = b["payload"]
            records = payload["records"]
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(400, "malformed donation")
        if payload.get("format") != "prosper-training/1" or not isinstance(records, list) or not records:
            raise HTTPException(400, "unsupported donation format")
        jti = claims["jti"]
        if now() - last_donation.get(jti, 0) < 3600:          # kept in memory only, never written next to the donation
            raise HTTPException(429, "You donated less than an hour ago. Try again later.")
        from core.training_export import Scrubber
        scrub = Scrubber([], pii=True)                     # defence in depth: scrub again on arrival, never trust the client
        clean = []
        for r in records:
            m = r.get("messages") if isinstance(r, dict) else None
            if not (isinstance(m, list) and len(m) == 3 and all(isinstance(x, dict) and isinstance(x.get("content"), str) for x in m)):
                continue
            clean.append({"messages": [{"role": x.get("role", ""), "content": scrub(x["content"])} for x in m],
                          "meta": {k: v for k, v in (r.get("meta") or {}).items() if isinstance(v, (str, int, float, bool)) and k != "path"}})
        if not clean:
            raise HTTPException(400, "no valid records")
        # Nothing here identifies the donor: the licence was checked above and is not stored. The donor's copy of Prosper keeps this random
        # receipt, and only the receipt can delete the donation.
        receipt = secrets.token_urlsafe(24)
        donations_dir.mkdir(parents=True, exist_ok=True)
        out = donations_dir / f"{receipt}.jsonl"
        out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in clean))
        try:
            out.chmod(0o600)
        except OSError:
            pass
        last_donation[jti] = now()
        return {"stored": len(clean), "receipt": receipt, "consent_version": payload.get("consent_version", "")}

    @app.post("/donate/withdraw")
    async def donate_withdraw(request: Request):
        if donations_dir is None:
            raise HTTPException(404, "donations are not enabled on this server")
        b = await request.json()
        n = 0
        for rc in b.get("receipts", []):
            f = donations_dir / f"{rc}.jsonl" if isinstance(rc, str) and rc.replace("-", "").replace("_", "").isalnum() else None
            if f and f.is_file():
                n += sum(1 for _ in f.open())
                f.unlink()
        return {"deleted": n}

    # ---- private download: PIN -> short-lived signed link -> a copy stamped with this customer's mark
    release_dir = Path(os.getenv("PROSPER_RELEASE_DIR", "")) if os.getenv("PROSPER_RELEASE_DIR") else None
    link_secret = (os.getenv("PROSPER_DOWNLOAD_SECRET", "").encode() or hashlib.sha256(b"prosper-download|" + (key or b"")).digest())
    LINK_SECONDS = 900
    MAX_STAMPS_PER_DAY = 5
    issued: dict = {}

    def _platforms() -> dict:
        """{'linux': file, 'windows': file, ...} from the zips in the release folder: prosper-<version>-<sys>-<arch>-cp<py>.zip"""
        out: dict = {}
        if not release_dir or not release_dir.is_dir():
            return out
        names = {"linux": "linux", "win32": "windows", "darwin": "macos"}
        for f in sorted(release_dir.glob("prosper-*.zip")):
            for tag, label in names.items():
                if f"-{tag}-" in f.name:
                    out[label] = f
        return out

    def _sign(payload: dict) -> str:
        body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
        return body + "." + hmac.new(link_secret, body.encode(), hashlib.sha256).hexdigest()

    def _unsign(token: str) -> dict:
        try:
            body, sig = token.rsplit(".", 1)
            if not hmac.compare_digest(sig, hmac.new(link_secret, body.encode(), hashlib.sha256).hexdigest()):
                raise ValueError
            payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        except Exception:
            raise HTTPException(403, "this download link is not valid")
        if now() > payload.get("exp", 0):
            raise HTTPException(410, "this download link has expired: ask for a new one")
        return payload

    def _entitled(pin: str) -> dict:
        rec = pins.lookup_pin(pin)
        if rec is None:
            raise HTTPException(404, "PIN not found")
        if rec.get("revoked"):
            raise HTTPException(403, "This PIN was revoked. Contact support.")
        if rec.get("payment_failed"):
            raise HTTPException(403, "The last payment for this licence failed. Update your payment method, then try again.")
        if _term_over(rec, now()):
            raise HTTPException(403, "This licence's paid term has ended. Renew it, then try again.")
        return rec

    @app.get("/download", response_class=HTMLResponse)
    def download_page():
        from core.download_page import PAGE
        return PAGE

    @app.post("/download/link")
    def download_link(b: _DownloadLink):
        pin = b.pin.strip().upper()
        _entitled(pin)
        files = _platforms()
        f = files.get(b.platform)
        if f is None:
            raise HTTPException(404, f"no {b.platform} build is published yet" + (f" (available: {', '.join(sorted(files))})" if files else ""))
        day = int(now() // 86400)
        n = issued.get((pin, day), 0)
        if n >= MAX_STAMPS_PER_DAY:
            raise HTTPException(429, "Too many downloads today for this licence. Try again tomorrow or contact support.")
        issued[(pin, day)] = n + 1
        token = _sign({"j": _jti(pin), "p": pin, "pf": b.platform, "exp": int(now()) + LINK_SECONDS})
        return {"url": f"/dl/{token}", "expires_in": LINK_SECONDS, "filename": f.name, "platforms": sorted(files)}

    @app.get("/dl/{token}")
    def download(token: str):
        from core.release_stamp import stamp_zip
        payload = _unsign(token)
        pin = payload["p"]
        rec = _entitled(pin)                                     # re-checked: a PIN revoked after the link was made gets nothing
        f = _platforms().get(payload["pf"])
        if f is None or release_dir is None:
            raise HTTPException(404, "that build is no longer published")
        cache = release_dir / "issued"
        cache.mkdir(parents=True, exist_ok=True)
        out = cache / f"{_jti(pin)}-{int(f.stat().st_mtime)}-{f.name}"
        if not out.is_file():
            stamp_zip(f, out, rec.get("customer_email") or pin, release_dir / "watermarks.jsonl")
        _tell_owner(f"Prosper downloaded: {rec.get('customer_email') or _mask(pin)}",
                    f"A licensed build was just downloaded.\n\nCustomer : {rec.get('customer_email') or '(unknown)'}\nPIN      : {_mask(pin)}\nPlatform : {payload['pf']}\nFile     : {f.name}\nTime     : {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
        return FileResponse(out, media_type="application/zip", filename=f.name)

    return app
