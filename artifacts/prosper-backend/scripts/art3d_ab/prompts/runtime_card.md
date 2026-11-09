PROSPER 3D RUNTIME (already in the project; you write ONLY main.js against it)

The runtime owns the renderer, post-processing, lighting, sky, fog, menus, HUD styling, audio and input. Do NOT create a WebGLRenderer, lights, a sky, fog, a requestAnimationFrame loop, or menu / game-over DOM: call the runtime.

```js
import * as THREE from 'three';
import { Game, ChaseCam, TopDownCam, StaticWorld, AABB, Mover, Pool, hitXZ, dress, scatter, groundPlane, clamp, lerp, damp, dampAngle, rand, pick, rng } from './runtime/index.js';

const game = new Game({ title: 'NAME', subtitle: 'one line goal', help: [['WASD', 'move'], ['SPACE', 'chop']],
  theme: { accent: '#ffb347', accent2: '#7bd389', bg: '#1a120b' }, bestKey: 'unique-id', bloom: 0.15 });
await game.boot({ models: { tree: 'asset_manifest/assets3d/tree.glb', ... } });   // loads models, shows the title menu; Enter/Space/click starts
```
- `game.scene`, `game.camera`, `game.t` (seconds played), `game.score`, `game.mode` ('menu' | 'playing' | 'paused' | 'over').
- `game.onStart = () => {}` reset the world for a new run. `game.onUpdate = (dt) => {}` fixed 1/60 s game logic, runs only while playing. `game.onRender = (dt) => {}` every frame (camera, animation). `game.onIdle = (dt) => {}` while the menu shows (orbit the camera).
- `game.win('line', score)` / `game.lose('line', score)` show the result screen; Enter restarts (onStart runs again).
- `game.state = () => ({ mode: game.mode, score: game.score, lives, time })` publishes numbers to the play gate.
- LOOK: `dress(game, { look, ground: { size: 160, color: 0x4a5a3a }, props: [{ model: 'tree', count: 60, height: [3, 6], clear: 22 }, ...], seed: 7 })` applies a named look (sun with shadows, fill light, gradient sky, fog, exposure) and scatters models over a varied ground; `clear` is the radius around the centre kept free. Looks: 'day', 'dusk', 'night', 'neon', 'overcast', 'desert', 'snow', 'space', 'noir', 'pastel'. Call it once after boot.
- MODELS: `game.assets.model(name, { height: 2 })` returns a new Object3D of a loaded model, scaled to that height, pivot at its feet, shadows on. `game.assets.animator(obj)` returns `{ play(clipName), update(dt) }` or null; character clips: 'idle', 'walk', 'sprint', 'jump'. `game.assets.batch(name, [{ x, z, y, ry, s }], { height })` draws many copies cheaply.
- Loaded kit (pass the ones you use in `models`, path `asset_manifest/assets3d/<name>.glb`): characters `character-oobi`, `character-oodi`, `character-ooli`, `character-oopi`, `character-oozi`; nature `tree`, `tree-pine`, `tree-snow`, `tree-pine-snow`, `flowers`, `rocks`; blocks `block-grass-large`, `block-snow-large`; items `coin-gold`, `coin-silver`, `flag`, `spring`; hazards `saw`, `spike-block`, `trap-spikes`.
- INPUT: `game.input.axis('move')` gives `{ x, y }` in -1..1 (y = forward, from WASD / arrows / stick / touch). `game.input.down('jump')` is held (Space), `game.input.pressed('jump')` is true once per press. `game.input.setTouchButtons([{ label: 'CHOP', action: 'jump' }])`.
- CAMERA: `const cam = new ChaseCam(game.camera, { distance: 9, height: 5, lookHeight: 1.2 }); cam.update(dt, player.position); cam.shake.add(0.3)`. `cam.moveVector(game.input.axis('move'))` returns the world-space direction (Vector3, y = 0) for camera-relative movement; turn the player to face it with `Math.atan2(v.x, v.z)`. Or `new TopDownCam(game.camera, { height: 22 })` with `cam.update(dt, pos)`.
- HUD: `const chip = game.ui.chip('tl' | 'tc' | 'tr' | 'bottom', 'LABEL', '0'); chip.set(value)`. `const bar = game.ui.bar('tl', 'TIME'); bar.set(0..1)`. `game.ui.toast('text')`, `game.ui.banner('text')`.
- AUDIO: `game.audio.play('pickup' | 'coin' | 'hit' | 'swing' | 'hurt' | 'powerup' | 'step' | 'land' | 'confirm' | 'deny')` (win and lose sounds play by themselves).
- COLLISION: `hitXZ(a, ra, b, rb)` circle overlap on the ground plane for positions a and b.
- Mark the player and every enemy with `obj.userData.body = true`.

Anything the kit does not have (a building, an animal, a log, a tool) you build as a THREE.Group of 6-20 primitives with MeshStandardMaterial({ flatShading: true, roughness: 0.85 }) in colours that fit the look, with a clear silhouette (walls + pitched roof + door; body + head + ears + four legs), castShadow on its meshes. Never a single box. Add a burst of small chips and `cam.shake.add` on hits, and a `game.ui.toast` on pickups.
