export const SCENE_KEYS = {
  PRELOADER: 'preloader',
  MAIN_MENU: 'main_menu',
  DECK_BUILDER: 'deck_builder',
  BATTLE_FIELD: 'battle_field',
  GAME_OVER: 'game_over',
  VICTORY: 'victory',
} as const;

export type SceneKey = (typeof SCENE_KEYS)[keyof typeof SCENE_KEYS];

export function isDeclaredSceneKey(key: string): boolean {
  return Object.values(SCENE_KEYS).includes(key as SceneKey);
}