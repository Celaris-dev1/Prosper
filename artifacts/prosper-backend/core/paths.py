"""Where Prosper keeps its working data. Docker and servers use /data; an ordinary user's machine cannot create it, so fall back to a folder in the home directory."""
import os
from pathlib import Path


def _pick() -> str:
    chosen = os.environ.get("PROSPER_DATA_ROOT")
    if chosen:
        try:
            Path(chosen).mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return chosen
    d = Path("/data")
    try:
        if d.is_dir() and os.access(d, os.W_OK):
            return str(d)
    except OSError:
        pass
    home = Path.home() / ".prosper" / "data"
    try:
        home.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return str(home)


DATA_ROOT = _pick()
