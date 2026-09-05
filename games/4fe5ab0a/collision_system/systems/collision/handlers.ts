import Phaser from 'phaser';
import { collisionEmitter, CollisionEventType, CoinCollectedPayload, BombHitPayload } from './events';

/**
 * Handles a coin collision.
 *
 * @param system - The owning CollisionSystem instance (provides score handling).
 * @param player - The player GameObject (unused but kept for signature compatibility).
 * @param coin   - The coin GameObject that was overlapped.
 */
export function handleCoin(
  system: CollisionSystem,
  player: Phaser.GameObjects.GameObject,
  coin: Phaser.GameObjects.GameObject
): void {
  // Prevent double processing if the coin is already destroyed.
  if (!coin.active) {
    return;
  }

  const points = 10;
  system.incrementScore(points);

  // Emit a high‑level event for other listeners (e.g., UI).
  const payload: CoinCollectedPayload = { points };
  collisionEmitter.emit(CollisionEventType.CoinCollected, payload);

  // Safely destroy the coin.
  coin.destroy();
}

/**
 * Handles a bomb collision.
 *
 * @param system - The owning CollisionSystem instance (provides invulnerability handling).
 * @param player - The player GameObject that was hit.
 * @param bomb   - The bomb GameObject that was overlapped.
 */
export function handleBomb(
  system: CollisionSystem,
  player: Phaser.GameObjects.GameObject,
  bomb: Phaser.GameObjects.GameObject
): void {
  // If the player is currently invulnerable, ignore the bomb.
  if (system.isInvulnerable()) {
    return;
  }

  // Trigger invulnerability window.
  system.startInvulnerability();

  // Emit a bomb hit event.
  const payload: BombHitPayload = { damage: 1 };
  collisionEmitter.emit(CollisionEventType.BombHit, payload);

  // Destroy the bomb.
  bomb.destroy();

  // Signal game over (the spec says bomb ends the game).
  collisionEmitter.emit(CollisionEventType.GameOver);
}

/**
 * Minimal interface that the CollisionSystem must implement for the handlers.
 * This avoids circular imports.
 */
export interface CollisionSystem {
  incrementScore(points: number): void;
  isInvulnerable(): boolean;
  startInvulnerability(): void;
}