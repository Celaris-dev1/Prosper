# Third-party software and assets (DRAFT: finish before release)

> A lawyer needs the real list, not this outline. Generate it from the lockfiles at release time and attach each licence text. Do not ship Prosper with only this page.

## Ships inside the release or its generated games
| Component | Licence (to confirm from the shipped version) | Notes |
|---|---|---|
| Phaser (2D engine) | MIT **[confirm version]** | Copied into each generated 2D game |
| three.js (3D engine) | MIT **[confirm version]** | Copied into each generated 3D game |
| Python packages in `requirements.txt` (FastAPI, uvicorn, pydantic, httpx, SQLAlchemy, numpy, faiss-cpu, networkx, beautifulsoup4, cryptography, PyJWT, …) | Mostly MIT/BSD/Apache-2.0 **[run a licence report; check faiss-cpu, aiomysql/asyncpg, any GPL/AGPL]** | Installed into the customer's private environment, not bundled, unless the release bundles them: **[confirm]** |
| Web interface dependencies (React, Vite, …) | **[generate with the lockfile]** | Built into the interface files in the release |
| Cython and compiled output | Apache-2.0 (tool); output is ours | |
| Kenney asset packs | CC0-1.0 (https://kenney.nl/support) | No attribution required, but we list them |
| Poly Haven models and textures | CC0 | |
| Other downloaded art, sound and models | Per file: CC0 or CC-BY only for release builds; each build writes `ATTRIBUTIONS.md` | CC-BY requires the credit to ship with the game |
| Fonts and icons | **[list each with licence, e.g. OFL]** | |

## Rules already in the product
- Release builds block assets whose licence is not on the allow-list.
- Every generated game ships `ATTRIBUTIONS.md`; the terms tell users to keep it.

## For the lawyer
Confirm there is no AGPL/GPL component linked into the distributed release, that CC-BY credits survive in the product, and that bundling Phaser/three.js into customers' games needs only the MIT notice.
