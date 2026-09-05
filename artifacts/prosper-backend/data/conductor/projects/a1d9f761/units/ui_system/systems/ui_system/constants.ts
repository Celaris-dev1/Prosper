export const UI_EVENTS = {
  SCORE_UPDATED: 'score_updated',
  COINS_UPDATED: 'coins_updated',
  DISTANCE_UPDATED: 'distance_updated',
  GAME_OVER: 'game_over',
} as const;

export const UI_COLORS = {
  HUD_TEXT: 0xffffff,
  GAME_OVER_BG: 0x000000,
  GAME_OVER_TEXT: 0xff0000,
} as const;

export const UI_FONTS = {
  HUD: 'Arial',
  GAME_OVER: 'Arial',
} as const;

export const UI_POSITIONS = {
  HUD_SCORE: { x: 20, y: 20 },
  HUD_COINS: { x: 20, y: 50 },
  HUD_DISTANCE: { x: 20, y: 80 },
  GAME_OVER_TITLE: { x: 400, y: 200 },
  GAME_OVER_SCORE: { x: 400, y: 300 },
  GAME_OVER_COINS: { x: 400, y: 350 },
  GAME_OVER_DISTANCE: { x: 400, y: 400 },
} as const;