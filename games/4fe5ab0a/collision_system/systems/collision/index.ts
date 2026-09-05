import Phaser from 'phaser';
import { setupCollisions } from './detector';
import { collisionEmitter, CollisionEventType } from './events';

/**
 * CollisionSystem orchestrates overlap detection and response for the
 * GameScene. It tracks the player's score, manages a short invulnerability
 * window after a bomb hit, and emits high‑level events for UI or game‑over
 * handling.
 */
export class CollisionSystem {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.GameObject;
  private coinGroup: Phaser.Physics.Arcade.Group;
  private bombGroup: Phaser.Physics.Arcade.Group;

  private _score: number = 0;
  private _invulnerable: boolean = false;
  private readonly INVULNERABLE_DURATION_MS = 500;

  constructor(
    scene: Phaser.Scene,
    player: Phaser.GameObjects.GameObject,
    coinGroup: Phaser.Physics.Arcade.Group,
    bombGroup: Phaser.Physics.Arcade.Group
  ) {
    this.scene = scene;
    this.player = player;
    this.coinGroup = coinGroup;
    this.bombGroup = bombGroup;

    // Wire up physics overlaps.
    setupCollisions(scene, player, coinGroup, bombGroup, this);

    // Optional: expose score via a simple event (useful for UI).
    collisionEmitter.on(CollisionEventType.CoinCollected, () => {
      // No‑op here; UI can listen directly to the emitter.
    });
  }

  /** Returns the current score. */
  get score(): number {
    return this._score;
  }

  /** Increments the internal score counter. */
  incrementScore(points: number): void {
    this._score += points;
  }

  /** Returns true if the player is currently invulnerable. */
  isInvulnerable(): boolean {
    return this._invulnerable;
  }

  /** Starts the invulnerability timer after a bomb hit. */
  startInvulnerability(): void {
    this._invulnerable = true;
    this.scene.time.delayedCall(this.INVULNERABLE_DURATION_MS, () => {
      this._invulnerable = false;
    });
  }

  /** Clean‑up method; call when the scene shuts down. */
  destroy(): void {
    collisionEmitter.removeAllListeners();
    // Groups and player are managed by the scene; no explicit destroy here.
  }
}