import { gameState } from './state';

/**
 * Public API to add points to the central game state.
 * Validates input before delegating to the state manager.
 *
 * @param points - non‑negative integer amount to add to the score
 */
export function addPoints(points: number): void {
  if (!Number.isInteger(points) || points < 0) {
    throw new Error('Points must be a non‑negative integer');
  }
  gameState.addPoints(points);
}