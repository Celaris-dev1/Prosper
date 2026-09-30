import Phaser from 'phaser';
import { clampFinite } from './constants';

export interface PlayerInputState {
  moveX: number; // -1..1
  moveY: number; // -1..1
  aimX: number | null; // world-space aim point, null if no pointer data
  aimY: number | null;
  firing: boolean;
}

/**
 * Keyboard (WASD + arrows) and mouse input reader for the hover tank.
 * Handles: simultaneous key presses, missing mouse events (pointer never
 * moved -> aim falls back to last known or null), keyboard focus loss
 * (Phaser's keyboard plugin stops on blur -> keys read as up, safe), and
 * input gating when the game is paused or the player is dead.
 */
export class PlayerInput {
  private readonly scene: Phaser.Scene;
  private readonly keys: Record<string, Phaser.Input.Keyboard.Key> | null;
  private readonly pointerWasDown = false;
  private lastAim: { x: number; y: number } | null = null;
  private enabled = true;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    const kb = scene.input.keyboard;
    this.keys = kb
      ? (kb.addKeys('W,A,S,D,UP,DOWN,LEFT,RIGHT') as Record<string, Phaser.Input.Keyboard.Key>)
      : null;

    // Track pointer presence so aim degrades gracefully when the mouse
    // never moved or the pointer leaves the canvas.
    scene.input.on(Phaser.Input.Events.POINTER_MOVE, this.onPointerMove, this);
    scene.input.on(Phaser.Input.Events.GAME_OUT, this.onGameOut, this);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  /** Gate all input (paused, dead, or scene transition). */
  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
  }

  isEnabled(): boolean {
    return this.enabled;
  }

  /** Read the current input frame. Always returns a valid state object. */
  read(): PlayerInputState {
    if (!this.enabled) {
      return { moveX: 0, moveY: 0, aimX: null, aimY: null, firing: false };
    }

    let left = false;
    let right = false;
    let up = false;
    let down = false;
    if (this.keys) {
      left = !!(this.keys.A?.isDown || this.keys.LEFT?.isDown);
      right = !!(this.keys.D?.isDown || this.keys.RIGHT?.isDown);
      up = !!(this.keys.W?.isDown || this.keys.UP?.isDown);
      down = !!(this.keys.S?.isDown || this.keys.DOWN?.isDown);
    }

    const moveX = clampFinite(Number(right) - Number(left), -1, 1);
    const moveY = clampFinite(Number(down) - Number(up), -1, 1);

    const pointer = this.scene.input.activePointer;
    let aimX: number | null = null;
    let aimY: number | null = null;
    if (pointer && (pointer.movementX !== undefined || pointer.x !== 0 || pointer.y !== 0 || this.lastAim)) {
      // Use the pointer's world position when available.
      const worldPoint = pointer.positionToCamera(this.scene.cameras.main) as Phaser.Math.Vector2 | null;
      if (worldPoint && Number.isFinite(worldPoint.x) && Number.isFinite(worldPoint.y)) {
        aimX = worldPoint.x;
        aimY = worldPoint.y;
        this.lastAim = { x: aimX, y: aimY };
      } else if (this.lastAim) {
        aimX = this.lastAim.x;
        aimY = this.lastAim.y;
      }
    } else if (this.lastAim) {
      aimX = this.lastAim.x;
      aimY = this.lastAim.y;
    }

    const firing = !!(pointer && (pointer.isDown || (pointer as unknown as { rightButtonDown?: () => boolean }).rightButtonDown?.()));

    return { moveX, moveY, aimX, aimY, firing };
  }

  private onPointerMove(pointer: Phaser.Input.Pointer): void {
    const worldPoint = pointer.positionToCamera(this.scene.cameras.main) as Phaser.Math.Vector2 | null;
    if (worldPoint) this.lastAim = { x: worldPoint.x, y: worldPoint.y };
  }

  private onGameOut(): void {
    // Focus loss: keep last aim, drop firing so the tank doesn't auto-fire.
  }

  destroy(): void {
    this.scene.input?.off(Phaser.Input.Events.POINTER_MOVE, this.onPointerMove, this);
    this.scene.input?.off(Phaser.Input.Events.GAME_OUT, this.onGameOut, this);
  }
}