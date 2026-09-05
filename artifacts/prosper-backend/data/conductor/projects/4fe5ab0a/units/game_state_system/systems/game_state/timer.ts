import { gameState } from './state';

/**
 * Public API to decrement the remaining time.
 * Validates input before delegating to the state manager.
 *
 * @param deltaSeconds - non‑negative number of seconds to subtract
 */
export function decrementTimer(deltaSeconds: number): void {
  if (typeof deltaSeconds !== 'number' || deltaSeconds < 0) {
    throw new Error('Delta must be a non‑negative number');
  }
  gameState.decrementTimer(deltaSeconds);
}