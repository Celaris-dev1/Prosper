import Phaser from 'phaser';
import type { AddonHost, AddonInstance } from '../host';

export interface BossConfig {
  bossWave: number;
  bossHealth: number;
  bossSpeed: number;
  shieldHealth: number;
  minionCount: number;
  spawnInterval: number;
}

export interface BossState {
  sprite: Phaser.Physics.Arcade.Image | null;
  hp: number;
  maxHp: number;
  shield: number;
  maxShield: number;
  wave: number;
  defeated: boolean;
  spawned: boolean;
}

export function pickTexture(scene: Phaser.Scene, keys: string[], fallback: string): string {
  for (const k of keys) if (scene.textures.exists(k)) return k;
  return scene.textures.exists(fallback) ? fallback : keys[0];
}

export function sfx(scene: Phaser.Scene, key: string, volume: number): void {
  try { if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume }); } catch { }
}

/** Screen flash + shake used for the boss entrance and its telegraphed attacks. */
export function telegraph(scene: Phaser.Scene, x: number, y: number, color: number, label: string): void {
  const ring = scene.add.circle(x, y, 90, color, 0.25).setDepth(24);
  const txt = scene.add.text(x, y, label, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '20px', color: '#ffffff',
    stroke: '#1a1a1a', strokeThickness: 5,
  }).setOrigin(0.5).setDepth(45).setAlpha(0);
  scene.tweens.add({ targets: ring, radius: 4, alpha: 0.9, duration: 700, onComplete: () => ring.destroy() });
  scene.tweens.add({ targets: txt, alpha: 1, y: y - 46, duration: 300, hold: 500, yoyo: true, onComplete: () => txt.destroy() });
  try { scene.cameras.main.shake(220, 0.006); } catch { }
}
