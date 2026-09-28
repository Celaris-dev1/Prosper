// Shared shot vocabulary for special_shots (no game imports).
import Phaser from 'phaser';

export type ShotType = 'normal' | 'bomb' | 'splitter' | 'heavy';
export type MImage = Phaser.Physics.Matter.Image;

export const ORDER: ShotType[] = ['normal', 'bomb', 'splitter', 'heavy'];
export const KEY_FOR: Record<ShotType, string> = {
  normal: '1', bomb: '2', splitter: '3', heavy: '4',
};
export const TINT: Record<ShotType, number | null> = {
  normal: null, bomb: 0xff6a5e, splitter: 0x5ec8ff, heavy: 0xc9a7ff,
};
export const HINT: Record<ShotType, string> = {
  normal: 'SHOT: NORMAL (1-4 to switch)',
  bomb: 'SHOT: BOMB — tap mid-air to detonate!',
  splitter: 'SHOT: SPLITTER — breaks into three!',
  heavy: 'SHOT: HEAVY — smashes through stone!',
};

export const NORMAL_SCALE = 0.68;
export const NORMAL_DENSITY = 0.001;

export function anyBody(o: unknown): any {
  return (o as { body?: unknown }).body as any;
}

export function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  try {
    if (scene.cache.audio.exists(key)) { scene.sound.play(key, { volume }); }
  } catch { /* audio is garnish */ }
}

/** Pick a loaded texture, falling back through the list. */
export function tex(scene: Phaser.Scene, ...keys: string[]): string {
  for (const k of keys) {
    try { if (scene.textures.exists(k)) { return k; } } catch { /* ignore */ }
  }
  return keys[keys.length - 1];
}

/** Small explosion garnish using only seed textures. */
export function boomFx(scene: Phaser.Scene, x: number, y: number, scale: number): void {
  try {
    const fx = scene.add.image(x, y, tex(scene, 'explosion', 'projectile'))
      .setDepth(20).setScale(0.3).setAngle(Phaser.Math.Between(0, 359));
    scene.tweens.add({
      targets: fx, scale, alpha: 0, duration: 450, ease: 'Quad.out',
      onComplete: () => { try { fx.destroy(); } catch { /* ignore */ } },
    });
    scene.cameras.main.shake(150, 0.005);
  } catch { /* ignore */ }
}
