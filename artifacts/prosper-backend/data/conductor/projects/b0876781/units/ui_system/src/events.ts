export const EVENTS = {
  SCORE_UPDATE: 'score-update',
  GAME_OVER: 'game-over',
  GAME_START: 'game-start',
} as const;

export type GameEvent = typeof EVENTS[keyof typeof EVENTS];