// Text formats and display thresholds for the UI/HUD unit.
// Kept in one place so combat_hud, title_screen and game_over_screen stay consistent.

export const HUD = {
  FONT_FAMILY: 'monospace',
  FONT_SIZE: 20,
  COLOR: '#ffffff',
  BEST_COLOR: '#ffd700',
  LIVES_COLOR: '#66ccff',
  WARNING_COLOR: '#ff4444',

  // Layout
  MARGIN_X: 16,
  MARGIN_Y: 12,
  LIFE_ICON_SPACING: 40,
  MAX_LIFE_ICONS: 5,

  // Score formatting
  SCORE_LABEL: 'SCORE',
  BEST_LABEL: 'BEST',
  SCORE_PADDING: 6,
  MAX_SCORE: 999999999, // hard cap — anything beyond this clamps (overflow guard)

  // Refresh timing: HUD text is only rewritten when a value actually changes,
  // and at most once per this many ms when driven from update().
  REFRESH_MIN_INTERVAL_MS: 100,

  // Storage
  BEST_SCORE_STORAGE_KEY: 'voidrunner.bestScore',
} as const;

export const TITLE_SCREEN = {
  GAME_TITLE: 'VOID RUNNER',
  SUBTITLE: 'Squadrons inbound. Rocks drifting. Hold the line.',
  PROMPT: 'PRESS SPACE OR CLICK TO START',
  CONTROLS: 'WASD / ARROWS to steer   -   SPACE to fire',
  CREDITS: 'Art & SFX: CC0 assets (Kenney-style pack)',
  BLINK_INTERVAL_MS: 600,
} as const;

export const GAME_OVER_SCREEN = {
  TITLE: 'GAME OVER',
  FINAL_SCORE_LABEL: 'FINAL SCORE',
  BEST_LABEL: 'BEST',
  NEW_BEST_LABEL: 'NEW BEST SCORE!',
  PROMPT: 'PRESS SPACE OR CLICK TO RETRY',
  BLINK_INTERVAL_MS: 600,
} as const;

export const SCENE_KEYS = {
  PRELOADER: 'preloader',
  MAIN_MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
} as const;

/** Clamp a score-like value into the safe display range, rejecting NaN/Infinity. */
export function clampScore(value: unknown): number {
  const n = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(n) || n < 0) return 0;
  return Math.min(Math.floor(n), HUD.MAX_SCORE);
}

/** Zero-pad a score for display, e.g. 42 -> "000042". */
export function formatScore(value: number): string {
  return clampScore(value).toString().padStart(HUD.SCORE_PADDING, '0');
}