import Phaser from 'phaser';

// Animation keys for the slime avatar. Textures are preloaded by the
// asset_manifest preloader under their entity ids.
export const ANIMS = {
  PLAYER_WALK: 'player_walk',
} as const;

// Creates the player animations once per scene (idempotent — safe to call
// from any unit's create()).
export function createPlayerAnimations(scene: Phaser.Scene): void {
  if (scene.anims.exists(ANIMS.PLAYER_WALK)) return;
  scene.anims.create({
    key: ANIMS.PLAYER_WALK,
    frames: [
      { key: 'player_walk_a' },
      { key: 'player_walk_b' },
    ],
    frameRate: 10,
    repeat: -1,
  });
}

// State-driven animation selection: hurt > airborne > walking > idle.
export function updatePlayerAnimation(
  sprite: Phaser.Physics.Arcade.Sprite,
  state: { onGround: boolean; stunned: boolean; speedX: number; walkThreshold: number },
): void {
  if (state.stunned) {
    sprite.anims.stop();
    if (sprite.texture.key !== 'player_hit') sprite.setTexture('player_hit');
    return;
  }
  if (!state.onGround) {
    sprite.anims.stop();
    if (sprite.texture.key !== 'player_jump') sprite.setTexture('player_jump');
    return;
  }
  if (Math.abs(state.speedX) > state.walkThreshold) {
    sprite.anims.play(ANIMS.PLAYER_WALK, true);
    return;
  }
  sprite.anims.stop();
  if (sprite.texture.key !== 'player_idle') sprite.setTexture('player_idle');
}