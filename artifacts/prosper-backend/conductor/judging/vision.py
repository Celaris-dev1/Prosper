"""Vision calls for the judges, over the OpenAI-protocol providers in ~/.prosper/providers.json.

Keys are read from that file and never logged. Every function returns None when no provider answered, which callers must
treat as "unmeasured", never as a pass.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Sequence

PROVIDERS_FILE = Path(os.environ.get("PROSPER_PROVIDERS_FILE", str(Path.home() / ".prosper" / "providers.json")))
# Vision-capable providers, tried in order; override with PROSPER_JUDGE_PROVIDERS=name1,name2.
DEFAULT_PROVIDERS = ("nara-1", "modelrouter-1")
TIMEOUT_S = 120


def _providers(names: Optional[Sequence[str]] = None) -> list:
    """Provider entries (name, base_url, api_key, model) for the judges, from the same file the pipeline uses.
    Keys stay in memory; nothing here logs or returns them."""
    try:
        cfg = json.loads(PROVIDERS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    names = list(names) if names else [
        n.strip() for n in os.environ.get("PROSPER_JUDGE_PROVIDERS", ",".join(DEFAULT_PROVIDERS)).split(",") if n.strip()]
    if not any(isinstance(cfg.get(n), dict) for n in names):
        # None of the preferred judges is configured here: every provider the user set up is a Prosper model and
        # can look at a screenshot, so judge with those (a provider that rejects images answers None, never a verdict).
        names = [n for n, v in cfg.items() if isinstance(v, dict)]
    out = []
    for n in names:
        p = cfg.get(n)
        if isinstance(p, dict) and p.get("api_key") and p.get("base_url"):
            out.append({"name": n, "base_url": p["base_url"].rstrip("/"), "api_key": p["api_key"], "model": p.get("model", "")})
    return out


def _post(url: str, payload: dict, headers: dict) -> Optional[dict]:
    # Python's default user-agent is refused by some gateways (HTTP 403, "error code: 1010").
    headers = {"User-Agent": "prosper-conductor/5.5", **headers}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _b64(path: str) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode()


def _chat(p: dict, system: str, prompt: str, images: Sequence[str]) -> Optional[str]:
    content: list = [{"type": "text", "text": prompt}]
    for im in images:
        content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + _b64(im)}})
    d = _post(p["base_url"] + "/chat/completions",
              {"model": p["model"], "temperature": 0, "max_tokens": 4096,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]},
              {"Content-Type": "application/json", "Authorization": "Bearer " + p["api_key"]})
    try:
        return (d["choices"][0]["message"]["content"] or "").strip() or None
    except (TypeError, KeyError, IndexError):
        return None


def families() -> list:
    """Judge provider names in preference order. Each is a different model family, so a vote across
    them is a vote across families (a family never grades its own kind alone)."""
    return [p["name"] for p in _providers()]


def ask(system: str, prompt: str, images: Sequence[str] = (), providers: Optional[Sequence[str]] = None) -> Optional[str]:
    """One vision call. Returns the model text, or None when no provider answered.
    `providers` limits the call to those names, in order."""
    for p in _providers(providers):
        text = _chat(p, system, prompt, images)
        if text:
            return text
    return None


def parse_json(text: Optional[str]) -> Optional[dict]:
    """Pull the last JSON object out of a reply (models wrap it in prose or fences)."""
    if not text:
        return None
    for cand in reversed(re.findall(r"\{.*\}", text, re.S)):
        try:
            v = json.loads(cand)
            if isinstance(v, dict):
                return v
        except ValueError:
            continue
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            if depth == 0:
                try:
                    v = json.loads(text[start:i + 1])
                    if isinstance(v, dict):
                        return v
                except ValueError:
                    break
                break
        start = text.find("{", start + 1)
    return None
