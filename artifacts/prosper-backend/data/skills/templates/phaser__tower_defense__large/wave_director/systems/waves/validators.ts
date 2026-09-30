/**
 * validators.ts — input validation for the wave director.
 *
 * Every externally-triggered operation (start wave, early-call, pause, resume)
 * funnels through these pure predicates so bad input can never crash the game
 * or corrupt wave state.
 */

import { WAVES, TOTAL_WAVES, BOSS_WAVE_INDEX, WaveDefinition, WaveState } from './wave_state';

export interface ValidationResult {
  ok: boolean;
  /** Machine-readable reason when !ok. */
  reason?: string;
  /** Human-readable message safe to show on the HUD. */
  message?: string;
}

const OK: ValidationResult = { ok: true };

function fail(reason: string, message: string): ValidationResult {
  return { ok: false, reason, message };
}

/** Is `index` a legal 1-based wave index into the wave table? */
export function isValidWaveIndex(index: number): boolean {
  return Number.isInteger(index) && index >= 1 && index <= TOTAL_WAVES;
}

/** Fetch a wave definition safely; returns null when out of bounds. */
export function getWaveDefinition(index: number): WaveDefinition | null {
  if (!isValidWaveIndex(index)) return null;
  return WAVES[index - 1] ?? null;
}

/**
 * Validate a request to start (or early-call) wave `index`.
 * Returns ok:true, or a structured rejection.
 */
export function validateStartWave(state: WaveState, index: number): ValidationResult {
  if (!Number.isFinite(index) || !Number.isInteger(index)) {
    return fail('invalid_index', 'Wave index must be an integer.');
  }
  if (index < 1) {
    return fail('index_below_range', 'Wave index must be at least 1.');
  }
  if (index > TOTAL_WAVES) {
    // Requesting a wave past the last is not an error — it triggers victory.
    if (state.victory) {
      return fail('already_victorious', 'Victory has already been achieved.');
    }
    return OK;
  }
  if (state.victory) {
    return fail('already_victorious', 'Victory has already been achieved.');
  }
  if (state.waveInProgress) {
    return fail('wave_in_progress', 'Current wave must be cleared first.');
  }
  if (state.phase === 'countdown') {
    return fail('countdown_running', 'Countdown already running — use early call to skip it.');
  }
  if (state.paused) {
    return fail('paused', 'Cannot start a wave while paused.');
  }
  // Only the next wave in sequence may be started normally.
  if (index !== state.currentWave + 1) {
    return fail('out_of_sequence', `Next wave is ${Math.min(state.currentWave + 1, TOTAL_WAVES)}.`);
  }
  return OK;
}

/**
 * Validate an "early call" button press: skipping the inter-wave countdown to
 * start the next wave immediately. Legal only while a countdown is running,
 * the game is not paused, and a next wave exists.
 */
export function validateEarlyCall(state: WaveState): ValidationResult {
  if (state.victory) {
    return fail('already_victorious', 'Victory has already been achieved.');
  }
  if (state.phase !== 'countdown') {
    return fail('no_countdown', 'No countdown to skip.');
  }
  if (state.paused) {
    return fail('paused', 'Cannot early-call while paused.');
  }
  if (state.currentWave + 1 > TOTAL_WAVES) {
    return fail('no_next_wave', 'No further waves remain.');
  }
  return OK;
}

/** Validate a pause request. */
export function validatePause(state: WaveState): ValidationResult {
  if (state.paused) return fail('already_paused', 'Game is already paused.');
  if (state.phase === 'idle' || state.phase === 'victory') {
    return fail('nothing_to_pause', 'Nothing is currently running.');
  }
  return OK;
}

/** Validate a resume request. */
export function validateResume(state: WaveState): ValidationResult {
  if (!state.paused) return fail('not_paused', 'Game is not paused.');
  return OK;
}

/** True when the given wave index is the boss wave. */
export function isBossWave(index: number): boolean {
  return index === BOSS_WAVE_INDEX;
}

/** Structural sanity check of the wave table itself (used by tests). */
export function validateWaveTable(): ValidationResult {
  if (WAVES.length !== TOTAL_WAVES) {
    return fail('table_size_mismatch', `Wave table has ${WAVES.length} entries, expected ${TOTAL_WAVES}.`);
  }
  for (let i = 0; i < WAVES.length; i++) {
    const w = WAVES[i];
    if (w.index !== i + 1) {
      return fail('index_mismatch', `Wave at position ${i} has index ${w.index}.`);
    }
    if (!w.groups.length) {
      return fail('empty_wave', `Wave ${w.index} has no groups.`);
    }
    for (const g of w.groups) {
      if (!g.kind || g.count < 1 || g.intervalMs < 0 || g.delayMs < 0) {
        return fail('bad_group', `Wave ${w.index} has an invalid group.`);
      }
    }
  }
  const boss = WAVES[TOTAL_WAVES - 1];
  if (!boss || !boss.isBoss) {
    return fail('missing_boss', 'Final wave must be the boss wave.');
  }
  return OK;
}