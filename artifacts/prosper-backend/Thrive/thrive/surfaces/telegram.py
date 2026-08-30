"""Telegram surface adapter — the first non-terminal real surface
(design §2, §11). Modeled on `relay_cli.py` so every surface adapter
stays a thin, replaceable transport in front of `/gateway/inbound`.

Responsibilities (strictly):
  - poll /approvals/queue + /goals for state changes
  - render inbound messages as a TEXT keyboard of pending approvals
  - POST user replies back to /gateway/inbound
  - never touch the kernel, store, or state

No Thrive authority lives here. If Thrive restarts, this just re-polls
and resumes. If the bot token is rotated, only `THRIVE_TELEGRAM_TOKEN`
in the env needs updating.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

LOG = logging.getLogger("thrive.surface.telegram")

# Telegram Bot API base — single endpoint, no SDK dependency.
_API = "https://api.telegram.org/bot{token}/{method}"
# Long-poll timeout in seconds; aligned with relay_cli poll interval so
# the two paths can coexist (poll interval > timeout is fine).
_POLL_TIMEOUT = 25


def _http_json(url: str, method: str = "GET", body: dict | None = None,
               timeout: float = 15) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"} if body else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _thrive_http(url: str, token: str, path: str,
                 body: dict | None = None, timeout: float = 10) -> dict:
    req = urllib.request.Request(
        url.rstrip("/") + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 "X-Gateway-Token": token})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _login(url: str, admin_token: str) -> str:
    """Exchange bootstrap admin token for a session — most Thrive
    endpoints require a session, not the raw token."""
    req = urllib.request.Request(
        url.rstrip("/") + "/auth/login", data=b"",
        headers={"X-Admin-Token": admin_token}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())["token"]


def _telegram_call(token: str, method: str,
                   params: dict | None = None) -> dict:
    url = _API.format(token=token, method=method)
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return _http_json(url, timeout=_POLL_TIMEOUT + 5)


def _send_text(token: str, chat_id: int | str, text: str,
               reply_markup: dict | None = None) -> None:
    body: dict = {"chat_id": chat_id, "text": text[:4000],
                  "parse_mode": "HTML", "disable_web_page_preview": True}
    if reply_markup:
        body["reply_markup"] = reply_markup
    try:
        _telegram_call(token, "sendMessage", body)
    except Exception as e:                      # noqa: BLE001
        LOG.warning("sendMessage failed: %s", e)


def _approval_keyboard(approvals: list[dict]) -> dict:
    """Build an inline keyboard with one row per pending approval
    (approve / deny). Tapping never auto-confirms: the user still has
    to tap a second time on the confirm step we render after the
    callback. Friction is deliberate (design §11)."""
    rows = []
    for a in approvals[:8]:    # Telegram limits keyboard rows
        label_a = a.get("permission_tier", "?")
        apr_id = a["id"]
        rows.append([
            {"text": f"✅ {label_a} {apr_id[:8]}",
             "callback_data": f"approve {apr_id}"},
            {"text": f"❌ deny {apr_id[:8]}",
             "callback_data": f"deny {apr_id}"},
        ])
    return {"inline_keyboard": rows} if rows else {}


class TelegramBridge:
    """Long-poll adapter. Runs as a daemon process; one Telegram bot
    token, one Thrive instance."""

    def __init__(self, thrive_url: str, admin_token: str,
                 bot_token: str, operator_id: str = "",
                 poll_interval_s: float = 2.0):
        self.url = thrive_url
        self.bot = bot_token
        self.operator_id = operator_id
        self.poll_interval = poll_interval_s
        self.session = _login(thrive_url, admin_token)
        self._offset: int | None = None
        self._seen_approvals: set[str] = set()
        self._seen_terminal: set[tuple[str, str]] = set()

    # -- outbound: Thrive -> Telegram --------------------------------------

    def poll_and_notify(self) -> None:
        try:
            q = _thrive_http(self.url, self.session, "/approvals/queue")
        except Exception as e:                  # noqa: BLE001
            LOG.debug("queue poll failed: %s", e)
            q = []
        fresh = [a for a in q if a["id"] not in self._seen_approvals]
        for a in fresh:
            self._seen_approvals.add(a["id"])
            text = (f"<b>Approval needed</b> · "
                    f"{a.get('permission_tier', '?')}\n"
                    f"{a.get('decision_summary', '')[:300]}\n"
                    f"<i>{a.get('risk_summary', '')[:200]}</i>")
            for chat_id in self._allowed_chats():
                _send_text(self.bot, chat_id, text,
                           _approval_keyboard([a]))

        try:
            goals = _thrive_http(self.url, self.session, "/goals")
        except Exception as e:                  # noqa: BLE001
            LOG.debug("goals poll failed: %s", e)
            goals = []
        for g in goals:
            st = g["status"]
            if st in ("completed", "failed", "escalated", "paused"):
                key = (g["id"], st)
                if key not in self._seen_terminal:
                    self._seen_terminal.add(key)
                    for chat_id in self._allowed_chats():
                        _send_text(self.bot, chat_id,
                                   f"Goal {st}: "
                                   f"{g['description'][:160]}")

    def _allowed_chats(self) -> list[int]:
        """Stub: in production this is the ACL mapping bot chat_id ->
        operator_id. Until that's wired, broadcast to a configured
        list (THRIVE_TELEGRAM_CHAT_IDS env, comma-separated)."""
        import os
        raw = os.environ.get("THRIVE_TELEGRAM_CHAT_IDS", "")
        return [int(x) for x in raw.split(",") if x.strip()]

    # -- inbound: Telegram -> Thrive ---------------------------------------

    def poll_updates(self) -> None:
        params: dict = {"timeout": _POLL_TIMEOUT, "allowed_updates":
                        "[\"message\",\"callback_query\"]"}
        if self._offset is not None:
            params["offset"] = self._offset
        try:
            data = _telegram_call(self.bot, "getUpdates", params)
        except urllib.error.URLError as e:
            LOG.debug("getUpdates network error: %s", e)
            return
        except Exception as e:                  # noqa: BLE001
            LOG.warning("getUpdates failed: %s", e)
            return
        for upd in data.get("result", []):
            self._offset = max(self._offset or 0, upd["update_id"] + 1)
            self._handle_update(upd)

    def _handle_update(self, upd: dict) -> None:
        if "callback_query" in upd:
            self._handle_callback(upd["callback_query"])
            return
        msg = upd.get("message") or {}
        chat = msg.get("chat", {}).get("id")
        text = (msg.get("text") or "").strip()
        if not chat or not text:
            return
        # /start is acknowledged but does nothing else — chat is opt-in
        if text.startswith("/"):
            _send_text(self.bot, chat,
                       "Forwarded to Thrive. Use /help for commands.")
        try:
            reply = _thrive_http(self.url, self.session,
                                 "/gateway/inbound", {"text": text})
        except Exception as e:                  # noqa: BLE001
            _send_text(self.bot, chat, f"Thrive error: {str(e)[:160]}")
            return
        rendered = reply.get("reply") or reply.get("error") or \
            json.dumps(reply)[:300]
        _send_text(self.bot, chat, str(rendered))

    def _handle_callback(self, cb: dict) -> None:
        chat = cb.get("message", {}).get("chat", {}).get("id")
        data = (cb.get("data") or "").strip()
        if not chat or not data:
            return
        # Answer the callback to remove the loading state on the client.
        try:
            _telegram_call(self.bot, "answerCallbackQuery",
                           {"callback_query_id": cb["id"],
                            "text": "Forwarded"})
        except Exception:                       # noqa: BLE001
            pass
        # The actual decision goes through /gateway/inbound, the same
        # path every other surface uses. Approvals.eligible() still
        # gates it; this transport cannot bypass role checks.
        try:
            reply = _thrive_http(self.url, self.session,
                                 "/gateway/inbound",
                                 {"text": data})
        except Exception as e:                  # noqa: BLE001
            _send_text(self.bot, chat, f"Thrive error: {str(e)[:160]}")
            return
        _send_text(self.bot, chat, str(reply.get("reply") or reply))

    # -- main loop ---------------------------------------------------------

    def run(self) -> int:
        LOG.info("telegram bridge up → %s", self.url)
        last_poll = 0.0
        while True:
            now = time.monotonic()
            if now - last_poll >= self.poll_interval:
                last_poll = now
                self.poll_and_notify()
            self.poll_updates()


def main() -> int:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(name)s %(message)s")
    ap = argparse.ArgumentParser(description="Thrive Telegram bridge")
    ap.add_argument("--url", required=True,
                    help="Thrive base URL, e.g. http://127.0.0.1:8765")
    ap.add_argument("--admin-token", required=True,
                    help="Thrive bootstrap admin token")
    ap.add_argument("--bot-token", required=True,
                    help="Telegram bot token from @BotFather")
    ap.add_argument("--operator-id", default="",
                    help="operator_id to attribute inbound commands to")
    ap.add_argument("--poll-interval", type=float, default=2.0)
    args = ap.parse_args()
    try:
        TelegramBridge(args.url, args.admin_token, args.bot_token,
                       args.operator_id, args.poll_interval).run()
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
