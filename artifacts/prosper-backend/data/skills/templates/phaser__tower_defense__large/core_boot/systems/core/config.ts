import Phaser from 'phaser';

/**
 * Global game configuration for Bastion Pass.
 * Exported as a plain object factory so integration_pass can merge/override
 * before instantiating the Phaser.Game.
 */

export interface BastionConfig {
  width: number;
  height: number;
  backgroundColor: string;
  scaleMode: Phaser.Scale.ScaleModeType;
  autoCenter: number;
  physics: string;
  pixelArt: boolean;
  roundPixels: boolean;
  debug: boolean;
}

export const GAME_WIDTH = 960;
export const GAME_HEIGHT = 640;

export const SCENE_KEYS = {
  BOOT: 'preloader',
  MAIN_MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
  VICTORY: 'victory',
} as const;

export type SceneKey = keyof typeof SCENE_KEYS;

/** The safe fallback scene: main_menu. */
export const FALLBACK_SCENE: string = SCENE_KEYS.MAIN_MENU;

/** Back-compat alias used by some importers. */
export const FALLBACK_SCENE_KEY = FALLBACK_SCENE;

/** Runtime whitelist check for scene keys. */
export function isSceneKey(key: unknown): boolean {
  return typeof key === 'string' &&
    Object.prototype.hasOwnProperty.call(SCENE_KEYS, key.toUpperCase()) === false
    ? false
    : typeof key === 'string' && Object.values(SCENE_KEYS).includes(key as never);
}

export function createGameConfig(): Record<string, unknown> {
  return {
    type: Phaser.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    backgroundColor: '#2d5a27',
    scale: {
      mode: Phaser.Scale.FIT,
      autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    physics: {
      default: 'arcade',
      arcade: {
        gravity: { x: 0, y: 0 },
        debug: false,
      },
    },
    pixelArt: true,
    roundPixels: true,
    // Scenes are registered by integration_pass; this config is data-only.
    scene: [],
  };
}

/** Shared default config object (data-only; integration_pass may override). */
export const GAME_CONFIG = createGameConfig();

/** Safe resize handling: clamp reported parent size to sane minimums. */
export function clampResize(width: number, height: number): { width: number; height: number } {
  const w = Number.isFinite(width) && width > 0 ? Math.floor(width) : GAME_WIDTH;
  const h = Number.isFinite(height) && height > 0 ? Math.floor(height) : GAME_HEIGHT;
  return { width: Math.max(320, w), height: Math.max(240, h) };
}