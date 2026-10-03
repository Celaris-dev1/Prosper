"""Release mode: a release build must never honour the developer licence bypass.

``PROSPER_DEV_MODE=true`` skips the licence check and the setup wizard. That is right for a developer machine and wrong for anything
shipped. A build is a *release* when the environment says ``PROSPER_RELEASE=1`` or a file named ``RELEASE`` sits next to ``main.py``
(``scripts/make_release.py`` writes it). In a release, ``dev_mode()`` is always False, whatever the environment says, and the attempt is logged.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

_TRUE = ("1", "true", "yes")
RELEASE_MARKER = Path(__file__).resolve().parents[1] / "RELEASE"
log = logging.getLogger("prosper.release")


def is_release() -> bool:
    return os.getenv("PROSPER_RELEASE", "").lower() in _TRUE or RELEASE_MARKER.is_file()


def dev_mode_requested() -> bool:
    return os.getenv("PROSPER_DEV_MODE", "").lower() in _TRUE


def dev_mode() -> bool:
    """True only on a developer build with PROSPER_DEV_MODE set."""
    if not dev_mode_requested():
        return False
    if is_release():
        log.error("PROSPER_DEV_MODE is set but this is a release build: the licence check stays ON")
        return False
    return True
