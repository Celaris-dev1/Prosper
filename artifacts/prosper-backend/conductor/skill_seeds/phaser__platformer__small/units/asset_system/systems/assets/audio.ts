import Phaser from 'phaser';
import { STORAGE } from '../../../core_config/systems/core/config';

// Browser storage can be unavailable (private mode, blocked site data);
// sound must keep working without it.
function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* ignore */
  }
}

export function isMuted(): boolean {
  return readStorage(STORAGE.MUTED) === '1';
}

export function setMuted(scene: Phaser.Scene, muted: boolean): void {
  writeStorage(STORAGE.MUTED, muted ? '1' : '0');
  scene.sound.mute = muted;
}

export function applyMute(scene: Phaser.Scene): void {
  scene.sound.mute = isMuted();
}

export function playSfx(scene: Phaser.Scene, key: string, volume = 0.6): void {
  if (!scene.cache.audio.exists(key)) return;
  scene.sound.play(key, { volume });
}

export function readBestScore(): number {
  return Number(readStorage(STORAGE.BEST_SCORE) || 0) || 0;
}

export function writeBestScore(score: number): void {
  writeStorage(STORAGE.BEST_SCORE, String(score));
}
