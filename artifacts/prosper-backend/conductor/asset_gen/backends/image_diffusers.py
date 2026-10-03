"""Text-to-image through diffusers on CPU (sdxs-512 in one step, tiny-sd in twenty)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

_PIPES: Dict[str, Any] = {}


def _pipe(repo: str):
    if repo not in _PIPES:
        import torch
        from diffusers import StableDiffusionPipeline
        _PIPES[repo] = StableDiffusionPipeline.from_pretrained(repo, torch_dtype=torch.float32, safety_checker=None)
        _PIPES[repo].set_progress_bar_config(disable=True)
    return _PIPES[repo]


def revision_of(repo: str) -> str:
    try:
        import urllib.request, json
        with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}", timeout=15) as r:
            return json.load(r).get("sha", "")
    except Exception:
        return ""


def generate(backend: Dict[str, Any], prompt: str, out: Path, seed: int = 1, size: int = 512, steps: Optional[int] = None) -> Dict[str, Any]:
    import torch
    n = steps or backend.get("steps") or 1
    pipe = _pipe(backend["repo"])
    guidance = 0.0 if n == 1 else 7.0
    img = pipe(prompt, num_inference_steps=n, guidance_scale=guidance, height=size, width=size, generator=torch.Generator().manual_seed(seed)).images[0]
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return {"size": size, "steps": n, "guidance": guidance}
