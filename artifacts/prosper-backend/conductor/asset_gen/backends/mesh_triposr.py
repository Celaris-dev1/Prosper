"""Single image -> vertex-coloured GLB with TripoSR (MIT) on CPU.

The inference code is vendored (``../vendor/tsr``). Two things are replaced at run time: ``torchmcubes`` (a compiled package that is
not on PyPI) by a scikit-image shim, and ``rembg`` (it downloads a model from GitHub) by ``cut_out`` below, a background key for
images generated on a plain light background.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

VENDOR = Path(__file__).resolve().parents[1] / "vendor"
_MODEL: Dict[str, Any] = {}


def _install_shims() -> None:
    if "torchmcubes" not in sys.modules:
        import torch
        from skimage.measure import marching_cubes as _mc
        shim = types.ModuleType("torchmcubes")

        def marching_cubes(vol, thresh):
            v, f, _, _ = _mc(vol.detach().cpu().numpy(), level=float(thresh))
            return torch.from_numpy(v.copy()).float(), torch.from_numpy(f.copy().astype("int64"))
        shim.marching_cubes = marching_cubes
        sys.modules["torchmcubes"] = shim
    if str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))


def cut_out(img, tolerance: float = 38.0):
    """RGBA from an RGB image with a plain light/grey background: the border colour is the key, the largest blob is kept."""
    from PIL import Image
    from skimage.measure import label
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    key = np.median(border, axis=0)
    dist = np.sqrt(((a - key) ** 2).sum(axis=2))
    # background = pixels like the border colour, or a light grey floor shadow, that connect to the picture's edge.
    # Flood-filling from the edge (not keying every similar pixel) keeps pale faces and highlights inside the object solid.
    chroma = a.max(axis=2) - a.min(axis=2)
    # the "pale, low-chroma pixel is floor or shadow" rule only holds for a pale backdrop; on a saturated one it would key away every white or
    # grey part of the object itself (a white robot lost its body and kept its blue trim)
    pale_backdrop = key.mean() > 150 and (key.max() - key.min()) < 22
    like_bg = (dist <= tolerance) | (((a.mean(axis=2) > 150) & (chroma < 22)) if pale_backdrop else False)
    from scipy.ndimage import binary_fill_holes
    from skimage.morphology import disk, opening
    lab_bg = label(like_bg, connectivity=1)
    edge_ids = set(np.unique(np.concatenate([lab_bg[0], lab_bg[-1], lab_bg[:, 0], lab_bg[:, -1]]))) - {0}
    mask = ~np.isin(lab_bg, list(edge_ids))
    mask = opening(mask, disk(2)).astype(bool)
    lab = label(mask, connectivity=2)
    if lab.max() > 0:
        sizes = np.bincount(lab.ravel()); sizes[0] = 0
        mask = lab == sizes.argmax()
    mask = binary_fill_holes(mask)
    alpha = (mask * 255).astype(np.uint8)
    out = np.dstack([a.astype(np.uint8), alpha])
    return Image.fromarray(out, "RGBA"), float(mask.mean())


def _model(repo: str):
    if repo not in _MODEL:
        _install_shims()
        from tsr.system import TSR
        m = TSR.from_pretrained(repo, config_name="config.yaml", weight_name="model.ckpt")
        m.renderer.set_chunk_size(8192)
        m.to("cpu")
        _MODEL[repo] = m
    return _MODEL[repo]


def generate(backend: Dict[str, Any], image_path: Path, out: Path, resolution: int = 160, max_faces: int = 20000, foreground: float = 0.85) -> Dict[str, Any]:
    import torch
    import trimesh
    from PIL import Image
    _install_shims()
    from tsr.utils import resize_foreground
    img = Image.open(image_path)
    rgba, coverage = cut_out(img)
    if coverage < 0.03 or coverage > 0.9:
        raise ValueError(f"the object does not stand out from the background (it covers {coverage:.0%} of the picture); use a plain light background")
    fg = resize_foreground(rgba, foreground)
    arr = np.asarray(fg).astype(np.float32) / 255.0
    arr = arr[:, :, :3] * arr[:, :, 3:4] + (1 - arr[:, :, 3:4]) * 0.5
    model = _model(backend["repo"])
    with torch.no_grad():
        codes = model([Image.fromarray((arr * 255.0).astype(np.uint8))], device="cpu")
    from tsr.utils import to_gradio_3d_orientation
    mesh = to_gradio_3d_orientation(model.extract_mesh(codes, resolution=resolution)[0])
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))     # TripoSR's own helper leaves the object lying down for a y-up engine; this makes it stand (checked on a tree and a barrel)
    parts = mesh.split(only_watertight=False)
    if len(parts) > 1:
        mesh = max(parts, key=lambda p: len(p.faces))                 # drop floating specks
    faces0 = len(mesh.faces)
    if faces0 > max_faces:
        try:
            small = mesh.simplify_quadric_decimation(face_count=max_faces)
            from scipy.spatial import cKDTree
            _, nearest = cKDTree(mesh.vertices).query(small.vertices)        # decimation drops vertex colours: copy them from the nearest original vertex
            small.visual = trimesh.visual.ColorVisuals(small, vertex_colors=np.asarray(mesh.visual.vertex_colors)[nearest])
            mesh = small
        except Exception:
            pass                                                      # decimation needs an optional package (fast_simplification); keep the full mesh
    b = mesh.bounds
    mesh.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -(b[0][2] + b[1][2]) / 2])
    mesh.apply_scale(1.0 / float(max(mesh.extents)))                   # longest side = 1 unit; the game scales it with assets.model(..., { scale })
    out.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(out)
    return {"resolution": resolution, "coverage": round(coverage, 3), "faces": int(len(mesh.faces)), "faces_before": int(faces0), "vertices": int(len(mesh.vertices))}
