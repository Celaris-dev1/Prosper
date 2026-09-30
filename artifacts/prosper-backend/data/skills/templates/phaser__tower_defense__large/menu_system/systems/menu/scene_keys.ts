import Phaser from 'phaser';

/**
 * Authoritative scene key strings for the Bastion Pass scene graph.
 * These MUST match the declared scene graph exactly:
 *   preloader, main_menu, game_over, victory, game
 */
export const SCENE_KEYS = {
  PRELOADER: 'preloader',
  MAIN_MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
  VICTORY: 'victory',
} as const;

export type SceneKey = (typeof SCENE_KEYS)[keyof typeof SCENE_KEYS];

export const ALL_SCENE_KEYS: readonly SceneKey[] = [
  SCENE_KEYS.PRELOADER,
  SCENE_KEYS.MAIN_MENU,
  SCENE_KEYS.GAME,
  SCENE_KEYS.GAME_OVER,
  SCENE_KEYS.VICTORY,
];

/** Shared visual style constants for menu scenes. */
export const MENU_STYLE = {
  FONT: 'Georgia, serif',
  TITLE_COLOR: '#f4d58d',
  TEXT_COLOR: '#e8e8e8',
  BUTTON_BG: 0x2b2b3d,
  BUTTON_BG_DISABLED: 0x1a1a24,
  BUTTON_HOVER: 0x3d3d55,
  BUTTON_TEXT: '#ffffff',
} as const;

/** Texture key for the menu background image. */
export const MENU_BG_TEXTURE = 'menu-bg-mountains';

/** Credits text shown at the bottom of the main menu. */
export const MENU_CREDITS = 'A Bastion Pass production - built with Phaser';

/** Returns true only for one of the declared scene key strings. */
export function isSceneKey(key: unknown): key is SceneKey {
  return typeof key === 'string' && (ALL_SCENE_KEYS as readonly string[]).indexOf(key) !== -1;
}

/** Guard used by menu scenes before starting a transition. */
export function assertSceneKey(key: unknown): SceneKey {
  if (!isSceneKey(key)) {
    throw new Error(`Unknown scene key: ${String(key)}`);
  }
  return key as SceneKey;
}