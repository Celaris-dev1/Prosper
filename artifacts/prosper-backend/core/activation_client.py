"""How a Prosper install talks to the owner's activation service.

Two kinds of server answer to PROSPER_ACTIVATION_SERVER_URL:
  * the Python service (core/activation_server.py): POST {server}/activate, real HTTP status codes;
  * the Google Apps Script web app (deploy/google-apps-script/Code.gs): one URL, the action goes in the query string
    ({server}?action=activate), the answer always arrives with HTTP 200 and the real status in the body as "http_status",
    and the first reply is a 302 redirect that must be followed.
The callers (routes/activation.py, core/license_verifier.py) just see something with .status_code / .json() / .text / .raise_for_status().
"""
from __future__ import annotations

import json as _json

import httpx


def is_apps_script(server: str) -> bool:
    s = (server or "").lower().rstrip("/")
    return "script.google.com" in s or "script.googleusercontent.com" in s or (s.endswith("/exec") and "/macros/" in s)


class Reply:
    """An Apps Script answer, shaped like the part of httpx.Response the callers use."""
    def __init__(self, status_code: int, data: dict, text: str):
        self.status_code, self._data, self.text = status_code, data, text

    def json(self) -> dict:
        return self._data

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(f"activation server answered {self.status_code}", request=None, response=self)   # type: ignore[arg-type]


async def post(server: str, name: str, payload: dict, timeout: float = 15.0):
    """POST one activation call ('activate', 'verify' or 'deactivate') to whichever kind of server this is."""
    server = server.rstrip("/")
    if not is_apps_script(server):
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await client.post(f"{server}/{name}", json=payload)
    sep = "&" if "?" in server else "?"
    async with httpx.AsyncClient(timeout=max(timeout, 30.0), follow_redirects=True) as client:       # Apps Script cold starts take several seconds
        resp = await client.post(f"{server}{sep}action={name}", content=_json.dumps(payload), headers={"content-type": "text/plain"})
    try:
        data = resp.json()
    except ValueError:
        raise httpx.HTTPError(f"the Apps Script web app did not answer with JSON (HTTP {resp.status_code}): check the deployment's access is 'Anyone'")
    status = int(data.pop("http_status", resp.status_code)) if isinstance(data, dict) else resp.status_code
    return Reply(status, data if isinstance(data, dict) else {}, resp.text)
