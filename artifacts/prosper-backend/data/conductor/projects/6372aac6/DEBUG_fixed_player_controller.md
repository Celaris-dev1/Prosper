# DEBUG: player_controller hard-park — fixed & approved manually

## Project
6372aac6 ("Celaris") — unit `player_controller`, platform godot+gdscript, genre space_mmo

## Symptom
`L1_FAIL:reference_integrity` → patch loop exhausted (3 attempts) → `awaiting_review` (hard-park).
`test_summary: "Tests will be added in later chunks..."` → no tests written.

## Root cause
Chunked generator emitted **two divergent designs side-by-side**, creating a namespace collision:

1. **Flat design (complete, self-consistent):**
   - `player_controller.py` → imports `physics` / `input_handler` / `camera`
   - `physics.py` = `ShipPhysics` (apply_force/update_velocity/update_position/update_rotation)
   - `input_handler.py` = `InputHandler` (keyboard map, get_actions)
   - `camera.py` = `Camera` (smooth follow)
2. **Nested package (dead, divergent duplicate):**
   - `player_controller/` dir = `player_controller.py` **file** → package/module name collision in same folder
   - `player_controller/controller.py` etc. used DIFFERENT class names (PhysicsEngine/InputState/Vector3/CameraController)
   - its `__init__.py` re-exported names the package didn't actually define → reference_integrity failure
   - Nothing in the build imported the nested package → safe to remove

## Fix applied
- Removed dead nested `player_controller/` package (kept complete flat design)
- Refreshed `.prosper.json` manifest
- Re-ran L1 verifier: **PASS** (`reference_integrity: Checked 4 imports`)
- Smoke test: imports + `update(1/60)` frame sim OK
- Then approved via API

## Follow-up for pipeline (recommended)
- Chunked emission should de-duplicate same-named modules across root vs nested paths, or pick one design.
- If L1 fails on reference_integrity but the *other* design is importable, auto-consolidate instead of 3 identical rewrite patches.
