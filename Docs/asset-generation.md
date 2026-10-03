# Generating assets with local models

`conductor/asset_gen/` makes sprites, portraits and 3D props with models that run on a CPU. It exists to close asset gaps (character portraits, props no kit has) without a download licence problem, so **every model has to pass the licence policy first** and every output carries a provenance record.

## What runs

| backend | makes | model licence | speed on 4 CPU cores |
|---|---|---|---|
| `sdxs-512` | 512px images (one step) | OpenRAIL++ (use-restricted, output unencumbered) | 2-3 s |
| `tiny-sd` | 512px images (20 steps) | CreativeML OpenRAIL-M | ~40 s |
| `triposr` | image to coloured GLB mesh | MIT | ~20-35 s |
| `sd-turbo` | (refused) | Stability community licence, not recognised | - |

`python -m conductor.asset_gen list` shows what is allowed and installed. A model whose licence is non-commercial, custom or unknown is refused before anything is generated (`registry.usable`).

## Use

```bash
python -m conductor.asset_gen sprite "head and shoulders portrait of a sad old sailor, painterly" --to <asset dir> --name portrait_sailor --max-side 360
python -m conductor.asset_gen mesh "a wooden barrel with metal bands" --to <asset dir> --name barrel
python -m conductor.asset_gen audit <asset dir>      # generated records must still pass the licence policy
```

In the pipeline: `PROSPER_ASSET_GEN=1` turns on the router's last tier. When no kit has an asset, the router generates a sprite or a 3D model, returns it as tier 4 with the licence `generated`, and falls back exactly as before when anything fails. It is off by default because a CPU generation is slow.

## What the outputs are like (measured, not promised)

- **Portraits**: good. Painterly, usable as visual-novel art, transparent background; keep prompts about the subject only (a scenic prompt makes the model draw a scene behind it and the cut-out fails). Used in `phaser.narrative_ui.small`.
- **3D props**: rough. A pine tree and a barrel come out recognisable, coloured, upright and about 20k faces, but lumpy and low-detail. Fine for background props, not for hero assets.
- **Music/sound**: not generated. ACE-Step did not finish on this machine; the Stability audio models are licence-gated.

## Install (generation environment)

`torch` (CPU), `diffusers==0.30.3`, `transformers==4.44.2`, `huggingface_hub==0.25.2`, `numpy<2`, `omegaconf`, `einops`, `trimesh`, `scikit-image`, `pillow`, `imageio`, `fast_simplification` (optional: mesh decimation). The TripoSR inference code is vendored in `conductor/asset_gen/vendor/` (MIT); see its README for the two run-time substitutions.

Real-model test: `PROSPER_RUN_MODELS=1 python -m pytest tests/test_asset_gen.py`.
