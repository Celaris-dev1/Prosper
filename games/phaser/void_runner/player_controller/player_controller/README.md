# player_controller

Phaser player movement, input handling, animation FSM, and camera follow for Void Runner.

## Public API

```ts
import { PlayerController, PlayerAnimationState, PlayerControllerOptions }
  from './player_controller/PlayerController';

const player = new PlayerController({
  scene: this,                 // a Phaser.Scene with 'player_ship' + 'thruster' textures loaded
  x: 400, y: 500,
  speed: 320,                   // px/s
  fireCooldownMs: 180,
  onFire: (x, y) => combat.spawnPlayerLaser(x, y),
});

// in the scene's update():
player.update(delta);

player.takeDamage(350);  // red tint + 'damaged' state for 350ms
player.kill();           // 'dead' state, body disabled
player.destroy();        // frees sprite/thruster (auto on scene shutdown)
```

## Behavior

- WASD and arrow keys move the ship; movement is normalized so diagonals are not faster.
- Holding SPACE fires through the `onFire` callback, rate-limited by `fireCooldownMs`.
- Animation FSM states: `idle | moving | firing | damaged | dead`, mirrored on the sprite
  as the data key `animationState` for other systems to read.
- The `thruster` flame is shown under the ship while moving, with flicker alpha.
- The camera follows the player with light lerp (0.12).
- The ship is clamped to `bounds` (defaults to the scene's full size).
- Textures used (loaded by the preloader under these keys): `player_ship`, `thruster`.

This unit is export-only: integration_pass instantiates the game and wires scenes.