"""User-defined LLM providers: a name, a base URL, an API key, a model and a protocol (OpenAI-style or Anthropic).

Prosper is self-hosted, so each user brings their own keys. A custom provider is the user's explicit choice and goes first in the
attempt list; the built-in providers stay behind it as fallbacks. Keys live in a file under the user's home directory
(`~/.prosper/providers.json`, mode 600, or `PROSPER_CUSTOM_PROVIDERS_FILE`), never in the repository, and the API never returns a key.

    add(name, base_url, api_key, model, protocol="openai", slots=4)
    remove(name) / listing() / attempts() / protocol_of(name) / slots_of(name)
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROTOCOLS = ("openai", "anthropic")
_NAME = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")
_RESERVED = {
    "fireworks", "google", "groq", "openrouter", "openai", "tokenmix", "nvidia", "codecraft", "vyce", "hcn", "xkiro", "siliconflow",
    "seekai", "kios", "gwarden", "airforce", "gateai", "tokenharbor", "mistral", "puter", "anthropic",
}
_LOCK = threading.Lock()


def _path() -> Path:
    raw = os.getenv("PROSPER_CUSTOM_PROVIDERS_FILE")
    return Path(raw) if raw else Path.home() / ".prosper" / "providers.json"


def _read() -> Dict[str, dict]:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except Exception:
        data = {}
    out = data if isinstance(data, dict) else {}
    # headless setups: PROSPER_CUSTOM_PROVIDERS='[{"name":..,"base_url":..,"api_key":..,"model":..,"protocol":..}]'
    try:
        for e in json.loads(os.getenv("PROSPER_CUSTOM_PROVIDERS") or "[]"):
            if isinstance(e, dict) and e.get("name") and e["name"] not in out:
                out[str(e["name"])] = e
    except Exception:
        pass
    return out


def _write(data: Dict[str, dict]) -> None:
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, p)
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass


def _clean_base(base_url: str, protocol: str) -> str:
    b = (base_url or "").strip().rstrip("/")
    if protocol == "openai":
        b = re.sub(r"/chat/completions$", "", b)
    else:
        b = re.sub(r"/v1/messages$|/messages$", "", b)
    return b


def validate(name: str, base_url: str, api_key: str, model: str, protocol: str) -> Optional[str]:
    """None when the entry is usable, else the reason it is not."""
    if not _NAME.match(name or ""):
        return "name must be 2-32 characters: lowercase letters, digits, - or _, starting with a letter"
    if name in _RESERVED:
        return f"'{name}' is a built-in provider name; pick another"
    if protocol not in PROTOCOLS:
        return f"protocol must be one of {', '.join(PROTOCOLS)}"
    if not re.match(r"^https?://[^\s/]+", (base_url or "").strip()):
        return "base_url must start with http:// or https://"
    if not (api_key or "").strip():
        return "api_key is empty"
    if not (model or "").strip():
        return "model is empty"
    return None


def add(name: str, base_url: str, api_key: str, model: str, protocol: str = "openai", slots: int = 4, max_prompt_tokens: int = 0) -> None:
    name = (name or "").strip().lower()
    protocol = (protocol or "openai").strip().lower()
    why = validate(name, base_url, api_key, model, protocol)
    if why:
        raise ValueError(why)
    with _LOCK:
        data = _read()
        data[name] = {"name": name, "base_url": _clean_base(base_url, protocol), "api_key": api_key.strip(), "model": model.strip(),
                      "protocol": protocol, "slots": max(int(slots), 0), "max_prompt_tokens": max(int(max_prompt_tokens or 0), 0)}
        _write({k: v for k, v in data.items() if k in _file_names() or k == name})


def _file_names() -> set:
    try:
        d = json.loads(_path().read_text(encoding="utf-8"))
        return set(d) if isinstance(d, dict) else set()
    except Exception:
        return set()


def remove(name: str) -> bool:
    with _LOCK:
        try:
            d = json.loads(_path().read_text(encoding="utf-8"))
        except Exception:
            return False
        if not isinstance(d, dict) or name not in d:
            return False
        del d[name]
        _write(d)
        return True


def _entries() -> List[dict]:
    out = []
    for name, e in _read().items():
        protocol = str(e.get("protocol") or "openai").lower()
        if validate(str(name), str(e.get("base_url") or ""), str(e.get("api_key") or ""), str(e.get("model") or ""), protocol):
            continue                                   # a hand-edited bad entry is skipped, not fatal
        out.append({"name": str(name), "base_url": _clean_base(str(e["base_url"]), protocol), "api_key": str(e["api_key"]),
                    "model": str(e["model"]), "protocol": protocol, "slots": int(e.get("slots", 4) or 0),
                    "max_prompt_tokens": int(e.get("max_prompt_tokens") or 0)})
    return out


def listing() -> List[dict]:
    """Entries for display: the key is replaced by its last four characters."""
    return [{"name": e["name"], "base_url": e["base_url"], "model": e["model"], "protocol": e["protocol"], "slots": e["slots"],
             "api_key": "…" + e["api_key"][-4:]} for e in _entries()]


def attempts(prompt_tokens: int = 0) -> List[Tuple[str, str, str, List[str]]]:
    """[(name, base_url, model, [keys])] in the shape cost_router.build_attempt_list returns. Several keys may be comma-separated.
    An entry with `max_prompt_tokens` (a per-minute token cap such as Groq's 8k) is left out of requests bigger than that."""
    return [(e["name"], e["base_url"], e["model"], [k.strip() for k in e["api_key"].split(",") if k.strip()]) for e in _entries()
            if not (prompt_tokens and e["max_prompt_tokens"] and prompt_tokens > e["max_prompt_tokens"])]


def protocol_of(name: str) -> str:
    for e in _entries():
        if e["name"] == name:
            return e["protocol"]
    return "openai"


def slots_of(name: str) -> Optional[int]:
    for e in _entries():
        if e["name"] == name:
            return e["slots"]
    return None
