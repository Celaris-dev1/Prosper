import Phaser from 'phaser';
import { ANIMS } from './asset_keys';

// Frame animations built from the individual Kenney frame textures.
export function registerAnimations(scene: Phaser.Scene): void {
  const a = scene.anims;
  if (!a.exists(ANIMS.PLAYER_WALK)) {
    a.create({
      key: ANIMS.PLAYER_WALK,
      frames: [{ key: 'player_walk_a' }, { key: 'player_walk_b' }],
      frameRate: 8,
      repeat: -1,
    });
  }
  if (!a.exists(ANIMS.ENEMY_WALK)) {
    a.create({
      key: ANIMS.ENEMY_WALK,
      frames: [{ key: 'enemy_walk_a' }, { key: 'enemy_walk_b' }],
      frameRate: 4,
      repeat: -1,
    });
  }
  if (!a.exists(ANIMS.COIN_SPIN)) {
    a.create({
      key: ANIMS.COIN_SPIN,
      frames: [{ key: 'coin' }, { key: 'coin_side' }],
      frameRate: 4,
      repeat: -1,
    });
  }
  if (!a.exists(ANIMS.FLAG_WAVE)) {
    a.create({
      key: ANIMS.FLAG_WAVE,
      frames: [{ key: 'flag_a' }, { key: 'flag_b' }],
      frameRate: 3,
      repeat: -1,
    });
  }
}
