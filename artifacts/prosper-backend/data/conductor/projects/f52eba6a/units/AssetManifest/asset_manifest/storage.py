import json
import os
from .models import Manifest

def load_manifest(path: str) -> Manifest:
    if not os.path.exists(path):
        return Manifest()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return Manifest.from_dict(data)

def save_manifest(manifest: Manifest, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest.to_dict(), f, indent=2)