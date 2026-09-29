import Phaser from 'phaser';

export interface PlayerAnimationKeys {
  idle: string;
  walkA: string;
  walkB: string;
  jump: string;
}

const WALK_ANIMATION = 'player_controller_walk';

function textureExists(scene: Phaser.Scene, key: string): boolean {
  try {
    return Boolean(scene.textures?.exists(key));
  } catch {
    return false;
  }
}

export function ensurePlayerAnimations(
  scene: Phaser.Scene,
  keys: PlayerAnimationKeys,
): void {
  if (!scene.anims || !textureExists(scene, keys.walkA) || !textureExists(scene, keys.walkB)) {
    return;
  }

  try {
    if (!scene.anims.exists(WALK_ANIMATION)) {
      scene.anims.create({
        key: WALK_ANIMATION,
        frames: [{ key: keys.walkA }, { key: keys.walkB }],
        frameRate: 8,
        repeat: -1,
      });
    }
  } catch {
    // Animation assets or the scene animation manager may not be ready yet.
  }
}

export function updatePlayerAnimation(
  scene: Phaser.Scene,
  sprite: Phaser.Physics.Arcade.Sprite,
  keys: PlayerAnimationKeys,
  grounded: boolean,
  moving: boolean,
): void {
  const texture = grounded ? keys.idle : keys.jump;
  const desiredTexture = moving && grounded ? null : texture;

  try {
    if (moving && grounded && scene.anims?.exists(WALK_ANIMATION)) {
      sprite.anims.play(WALK_ANIMATION, true);
      return;
    }

    sprite.anims.stop();
    if (desiredTexture && textureExists(scene, desiredTexture)) {
      sprite.setTexture(desiredTexture);
    } else if (textureExists(scene, keys.idle)) {
      sprite.setTexture(keys.idle);
    }
  } catch {
    // Missing animation data should never interrupt player movement.
  }
}