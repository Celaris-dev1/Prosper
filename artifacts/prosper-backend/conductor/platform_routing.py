"""Which engine builds a request, and what shape the build takes.

Phaser builds 2D games; Godot (and Roblox) build 3D. A 2D request that names Godot is redirected
to Phaser, and a 3D request with no engine (or with Phaser) goes to Godot. Explicit choices of
another engine (Roblox, Unity, three.js, ...) are left alone.

Medium and large builds get a backend + client shape: a server owns the state and the Godot client
renders it. Small builds stay client-only.
"""
from __future__ import annotations

import os
import re
from typing import Optional, Tuple

# Engines that build 3D games. Godot is the default until the head-to-head comparison says otherwise;
# PROSPER_3D_ENGINE=threejs flips the default, and an explicit platform always wins.
ENGINES_3D = ("godot", "threejs")


def default_3d_engine() -> str:
    e = (os.environ.get("PROSPER_3D_ENGINE") or "godot").strip().lower().replace(".", "")
    return e if e in ENGINES_3D else "godot"

_SIGNALS_3D = [
    "3d", "3-d", "three dimensional", "three-dimensional", "first person", "first-person", "fps",
    "third person", "third-person", "over the shoulder", "over-the-shoulder", "voxel",
    "low poly", "low-poly", "open world 3d", "flight sim", "flight simulator",
]
_SIGNALS_2D = [
    "2d", "2-d", "side scroller", "side-scroller", "side-scrolling", "side scrolling", "top down",
    "top-down", "isometric", "pixel art", "pixel-art", "sprite", "retro arcade",
]
_SOLO = ["single player", "single-player", "singleplayer", "solo", "offline", "no multiplayer"]

# A request with any of these needs a server whatever its size.
_BACKEND_SIGNALS = [
    "multiplayer", "multi-player", "co-op", "coop", "online", "pvp", "mmo", "mmorpg", "leaderboard",
    "accounts", "account", "login", "log in", "sign up", "persistent", "persistence", "save progress",
    "matchmaking", "lobby", "guild", "nation", "trading", "marketplace", "economy",
]
_BIG_UNITS = 4


def _has(signal: str, text: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(signal) + r"(?![a-z0-9])", text) is not None


def _text(*parts: Optional[str]) -> str:
    return " " + " ".join((p or "") for p in parts).lower() + " "


def dimension_of(genre: Optional[str] = "", description: Optional[str] = "") -> str:
    """'3d' when the request asks for a 3D game, else '2d'. An explicit 2D cue beats a 3D one."""
    text = _text(genre, description)
    if any(_has(s, text) for s in _SIGNALS_2D):
        return "2d"
    return "3d" if any(_has(s, text) for s in _SIGNALS_3D) else "2d"


def route_platform(platform: Optional[str], genre: Optional[str] = "",
                   description: Optional[str] = "") -> Tuple[str, Optional[str]]:
    """(platform, reason). `reason` is set only when the request's platform was changed.

    2D goes to Phaser and 3D to the default 3D engine. An explicit 3D engine (godot or three.js) is
    respected when the request is 3D; a 2D request naming either is redirected to Phaser."""
    plat = (platform or "").strip().lower().split("+")[0].replace(".", "")
    dim = dimension_of(genre, description)
    if plat in ("", "godot", "threejs", "phaser", "javascript", "js", "generic-web"):
        if dim == "3d":
            if plat in ENGINES_3D:
                return plat, None
            eng = default_3d_engine()
            return eng, f"a 3D game: {eng} builds 3D" + (f" (was {plat})" if plat else "")
        if plat in ("", "godot", "threejs"):
            was = {"godot": " (Godot is for 3D)", "threejs": " (three.js is for 3D)"}.get(plat, "")
            return "phaser", "a 2D game: Phaser builds 2D" + was
    return (plat or "phaser"), None


def wants_backend(description: Optional[str] = "", n_units: int = 0) -> bool:
    text = _text(description)
    return n_units >= _BIG_UNITS or any(_has(s, text) for s in _BACKEND_SIGNALS)


def is_solo(description: Optional[str] = "") -> bool:
    text = _text(description)
    return any(_has(s, text) for s in _SOLO)


def build_shape(platform: Optional[str], description: Optional[str] = "", n_units: int = 0) -> str:
    """'client_server' (a Node backend plus a 3D client) or 'client_only'."""
    if (platform or "").split("+")[0].lower().replace(".", "") not in ENGINES_3D:
        return "client_only"
    return "client_server" if wants_backend(description, n_units) else "client_only"
