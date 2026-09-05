import Phaser from 'phaser';

/**
 * Types of collision events emitted by the CollisionSystem.
 */
export enum CollisionEventType {
  CoinCollected = 'CoinCollected',
  BombHit = 'BombHit',
  GameOver = 'GameOver',
}

/**
 * Payload for a CoinCollected event.
 */
export interface CoinCollectedPayload {
  /** Points awarded for the coin (default 10). */
  points: number;
}

/**
 * Payload for a BombHit event.
 */
export interface BombHitPayload {
  /** Damage or penalty (currently unused). */
  damage: number;
}

/**
 * Central event emitter for collision events.
 * Other systems (e.g., UI, score manager) can listen to these events.
 */
export const collisionEmitter = new Phaser.Events.EventEmitter();