#!/usr/bin/env python
"""Thrive relay — out-of-browser pings + commands (phase 4).

The template for ANY surface adapter, including a Hermes cron job:
  - polls Thrive for pending approvals + goal state changes
  - pops a DESKTOP notification (notify-send) on each new event
  - reads stdin lines and posts them to /gateway/inbound
    (status | goals | approve <apr_id> | deny <apr_id>)

Usage:
  python thrive/relay_cli.py --url http://127.0.0.1:8765 \
      --token thrive-dev-token [--interval 10]

Hermes hookup: run this under a Hermes cron/skill with stdin wired to
your chat surface; set THRIVE_NOTIFY_WEBHOOK_URL on the Thrive side if
you prefer push instead of pull.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request


def http(url: str, token: str, path: str, body: dict | None = None,
         timeout: float = 10) -> dict:
    req = urllib.request.Request(
        url.rstrip("/") + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}",
                 "X-Gateway-Token": token})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def login(url: str, admin_token: str) -> str:
    """Exchange the bootstrap admin token for a session token — polls
    hit normal operator endpoints which require a session."""
    req = urllib.request.Request(
        url.rstrip("/") + "/auth/login", data=b"",
        headers={"X-Admin-Token": admin_token}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())["token"]


def notify(title: str, message: str) -> None:
    try:
        subprocess.Popen(["notify-send", "-a", "Thrive", "-t", "10000",
                          title, message[:300]],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError:
        pass
    print(f"[ping] {title}: {message}", flush=True)


def poll_once(url: str, token: str, seen: dict) -> list[tuple[str, str]]:
    events = []
    q = http(url, token, "/approvals/queue")
    for a in q:
        key = f"apr:{a['id']}"
        if key not in seen:
            seen[key] = True
            events.append((
                f"Approval needed ({a.get('permission_tier', '?')})",
                f"{a.get('decision_summary', '')[:160]} "
                f"→ reply 'approve {a['id']}'"))
    goals = http(url, token, "/goals")
    for g in goals:
        st = g["status"]
        if st in ("completed", "failed", "escalated", "paused"):
            key = f"goal:{g['id']}:{st}"
            if key not in seen:
                seen[key] = True
                events.append((f"Goal {st}",
                               g["description"][:160]))
        else:
            seen.setdefault(f"goal:{g['id']}:active", True)
    return events


def main() -> int:
    ap = argparse.ArgumentParser(description="Thrive relay")
    ap.add_argument("--url", default="http://127.0.0.1:8765")
    ap.add_argument("--token", required=True)
    ap.add_argument("--interval", type=float, default=10.0)
    args = ap.parse_args()

    try:
        session = login(args.url, args.token)
    except (urllib.error.URLError, OSError) as e:
        print(f"login failed: {e}", file=sys.stderr)
        return 1

    seen: dict = {}
    # seed: don't ping for anything already pending/finished at startup
    try:
        for a in http(args.url, session, "/approvals/queue"):
            seen[f"apr:{a['id']}"] = True
        for g in http(args.url, session, "/goals"):
            if g["status"] in ("completed", "failed", "escalated",
                               "paused"):
                seen[f"goal:{g['id']}:{g['status']}"] = True
    except (urllib.error.URLError, OSError) as e:
        print(f"thrive unreachable: {e}", file=sys.stderr)

    last_poll = 0.0
    print(f"relay up → {args.url}  (type commands: status / goals / "
          f"approve <id> / deny <id>)", flush=True)
    while True:
        now = time.monotonic()
        if now - last_poll >= args.interval:
            last_poll = now
            try:
                for title, msg in poll_once(args.url, session, seen):
                    notify(title, msg)
            except (urllib.error.URLError, OSError) as e:
                print(f"[poll failed] {e}", file=sys.stderr)
        line = sys.stdin.readline()
        if line == "":                      # EOF — parent went away
            return 0
        cmd = line.strip()
        if not cmd:
            continue
        try:
            r = http(args.url, args.token, "/gateway/inbound",
                     {"text": cmd})
            print(json.dumps(r), flush=True)
        except (urllib.error.URLError, OSError) as e:
            print(f"[send failed] {e}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
