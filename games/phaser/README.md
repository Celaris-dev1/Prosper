# Phaser builds with recorded play-throughs

Finished Prosper builds that were run in the headless browser and recorded to video.
Each folder holds the merged game (`index.html`, `main.js`, the unit sources and assets)
and `demo.mp4`, the recording. Open `index.html` through any static file server.

| Folder | Build | Scale | Source project |
|---|---|---|---|
| `slime_hopper_4/` | Slime Hopper 4 | small | `a80199bd` |
| `void_runner/` | Void Runner | small | `b94f98b3` |
| `crystal_caverns/` | Crystal Caverns | medium | `45777d31` |

Copied from `artifacts/prosper-backend/data/conductor/projects/<id>/units/`, leaving out
`node_modules`, failed-attempt folders and repair leftovers.
