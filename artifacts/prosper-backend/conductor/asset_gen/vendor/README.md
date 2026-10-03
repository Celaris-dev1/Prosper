# vendor/

`tsr/` is the TripoSR inference code (https://github.com/VAST-AI-Research/TripoSR, MIT, Copyright (c) 2024 Tripo AI & Stability AI; licence text in `LICENSE-TripoSR.txt`).
It was taken from the project's Hugging Face Space (the GitHub repo is not reachable from every build machine) with one change:
`tsr/utils.py` no longer imports `rembg` (it downloads a model from GitHub at run time); background removal is done by `asset_gen/backends/mesh_triposr.py`.
The marching-cubes dependency `torchmcubes` (a compiled package that is not on PyPI) is replaced at import time by a scikit-image shim, also in `mesh_triposr.py`.
