// Coin Runner — shared configuration. Every other unit imports tuning and
// scene keys from here; nothing else defines them.

export const GAME_WIDTH = 960;
export const GAME_HEIGHT = 576;
export const TILE = 64;

// Scene keys must match the plan's scene contract exactly.
export const SCENE_KEYS = {
  PRELOADER: 'preloader',
  MAIN_MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
  OPTIONS_AUDIO: 'options_audio',
} as const;

export type SceneKey = (typeof SCENE_KEYS)[keyof typeof SCENE_KEYS];

// Arcade physics tuning. With these numbers a jump rises ~160px (2.5 tiles)
// and carries ~4 tiles horizontally, so level gaps are at most 3 tiles and
// platforms at most 2 tiles above the ground they are reached from.
export const PHYSICS = {
  GRAVITY: 1500,
} as const;

export const PLAYER = {
  SCALE: 0.55,
  RUN_SPEED: 280,
  ACCEL: 2200,
  DRAG: 2600,
  JUMP_VELOCITY: -700,
  JUMP_CUT: 0.45,          // velocity kept when jump is released early
  COYOTE_MS: 90,           // grace period to jump after leaving a ledge
  JUMP_BUFFER_MS: 120,     // jump pressed slightly before landing still counts
  STOMP_BOUNCE: -480,
  HURT_KNOCKBACK_X: 260,
  HURT_KNOCKBACK_Y: -380,
  INVULNERABLE_MS: 1500,
  START_LIVES: 3,
};

export const ENEMY = {
  SCALE: 0.8,
  SPEED: 80,
};

export const SCORE = {
  COIN: 10,
  STOMP: 50,
  LIFE_BONUS: 250,
  GOAL_BONUS: 500,
};

// Registry keys used to pass results between scenes.
export const REGISTRY = {
  LAST_RESULT: 'lastResult',
};

export const STORAGE = {
  BEST_SCORE: 'coin-runner.best',
  MUTED: 'coin-runner.muted',
};

export const DEPTH = {
  BACKGROUND: -10,
  LEVEL: 0,
  PICKUPS: 5,
  ENEMIES: 8,
  PLAYER: 10,
  HUD: 100,
};

export interface RunResult {
  won: boolean;
  score: number;
  coins: number;
  totalCoins: number;
  stomps: number;
  timeMs: number;
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  PLAYER.START_LIVES = Math.round(n(c.lives, 1, 9, PLAYER.START_LIVES));
  PLAYER.INVULNERABLE_MS = Math.round(n(c.hurtGraceMs, 500, 3000, PLAYER.INVULNERABLE_MS));
  SCORE.COIN = Math.round(n(c.coinPoints, 1, 50, SCORE.COIN));
  SCORE.STOMP = Math.round(n(c.stompPoints, 10, 200, SCORE.STOMP));
}
