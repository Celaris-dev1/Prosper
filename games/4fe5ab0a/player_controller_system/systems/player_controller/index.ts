import Phaser from 'phaser';
import { createInput } from './input';
import { applyMovement } from './movement';
import { clampToScreenBounds } from './bounds';

/**
 * PlayerControllerSystem wires keyboard input to a player sprite.
 * It is deliberately tolerant of missing sprites, paused scenes,
 * and the game‑over state.
 */
export class PlayerControllerSystem {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Sprite | null;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private readonly speed: number = 300; // pixels per second
  private gameOver: boolean = false;

  constructor(scene: Phaser.Scene, player: Phaser.GameObjects.Sprite | null) {
    this.scene = scene;
    this.player = player;
    this.cursors = createInput(scene);

    // Ensure the update loop runs even if the scene is paused; we respect pause manually.
    scene.events.on('update', this.update, this);
  }

  /**
   * Call when the game ends to stop further movement.
   */
  public setGameOver(flag: boolean): void {
    this.gameOver = flag;
  }

  /**
   * Core update called each frame (via scene 'update' event).
   */
  private update(time: number, delta: number): void {
    // Respect scene pause – Phaser emits update even when paused, so we guard.
    if (this.scene.sys.isPaused()) {
      return;
    }

    applyMovement(this.player, this.cursors, this.speed, delta, this.gameOver);
    clampToScreenBounds(this.player, this.scene);
  }

  /**
   * Detach listeners when the system is no longer needed.
   */
  public destroy(): void {
    this.scene.events.off('update', this.update, this);
  }
}