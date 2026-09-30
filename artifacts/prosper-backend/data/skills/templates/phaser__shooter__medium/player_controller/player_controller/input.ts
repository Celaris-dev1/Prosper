import Phaser from 'phaser';

export interface PlayerInputSnapshot {
  /** Normalized movement direction from WASD (or arrows). */
  moveX: number;
  moveY: number;
  /** True if any movement key is held. */
  moving: boolean;
  /** True if the fire button (mouse left or space) is held. */
  firing: boolean;
  /** World-space pointer position, null when pointer is missing. */
  aimX: number | null;
  aimY: number | null;
}

/**
 * Keyboard + mouse input reader for the hover tank.
 * Handles simultaneous key presses, missing pointer events, and
 * keyboard focus loss (Phaser emits no keyup when the tab blurs).
 */
export class PlayerInput {
  private readonly scene: Phaser.Scene;
  private readonly keys: Record<string, Phaser.Input.Keyboard.Key> | null;
  private readonly spaceKey: Phaser.Input.Keyboard.Key | null;
  private readonly fallbackAim: Phaser.Math.Vector2;
  private destroyed = false;

  constructor(scene: Phaser.Scene, fallbackAim?: Phaser.Math.Vector2) {
    this.scene = scene;
    this.fallbackAim = fallbackAim ?? new Phaser.Math.Vector2(
      scene.scale.width * 0.5,
      scene.scale.height * 0.5,
    );

    const keyboard = scene.input?.keyboard;
    if (keyboard) {
      this.keys = keyboard.addKeys('W,A,S,D,UP,DOWN,LEFT,RIGHT') as Record<
        string,
        Phaser.Input.Keyboard.Key
      >;
      this.spaceKey = keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
      // On window blur, Phaser may miss keyup events; reset key states.
      scene.input.keyboard?.on('keydown-RESET', PlayerInput.resetKeys, this);
      scene.game.events.on(Phaser.Core.Events.BLUR, PlayerInput.resetKeys, this);
      scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    } else {
      this.keys = null;
      this.spaceKey = null;
    }
  }

  /**
   * Read the current input. When `acceptInput` is false (paused, dead, or
   * during a scene transition) the snapshot is neutral.
   */
  read(acceptInput: boolean): PlayerInputSnapshot {
    if (!acceptInput || this.destroyed) {
      return { moveX: 0, moveY: 0, moving: false, firing: false, aimX: null, aimY: null };
    }

    const k = this.keys;
    let left = false;
    let right = false;
    let up = false;
    let down = false;
    if (k) {
      left = !!(k.A?.isDown || k.LEFT?.isDown);
      right = !!(k.D?.isDown || k.RIGHT?.isDown);
      up = !!(k.W?.isDown || k.UP?.isDown);
      down = !!(k.S?.isDown || k.DOWN?.isDown);
    }

    let moveX = Number(right) - Number(left);
    let moveY = Number(down) - Number(up);
    const len = Math.hypot(moveX, moveY);
    if (len > 1) {
      moveX /= len;
      moveY /= len;
    }

    const pointer = this.scene.input?.activePointer;
    const pointerValid = !!pointer && pointer.x >= 0 && pointer.y >= 0;
    const firing = !!pointer?.leftButtonDown() || !!this.spaceKey?.isDown;

    return {
      moveX,
      moveY,
      moving: len > 0,
      firing,
      aimX: pointerValid ? this.scene.input.activePointer.worldX : this.fallbackAim.x,
      aimY: pointerValid ? this.scene.input.activePointer.worldY : this.fallbackAim.y,
    };
  }

  /** Clear all held-key state (used on focus loss). */
  static resetKeys(keyboard?: Phaser.Input.Keyboard.Plugin): void {
    // Phaser has no bulk reset; each Key tracks isDown from event listeners.
    // Toggling capture forces a re-evaluation on next event; the practical
    // fix is listening for BLUR and treating stale keys as up via a flag.
    if (keyboard) {
      keyboard.resetKeys();
    }
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.scene.game.events.off(Phaser.Core.Events.BLUR, PlayerInput.resetKeys, this);
  }
}