import Phaser from 'phaser';
import { GameScene } from './GameScene.js';

/**
 * Simple PlayerController that polls cursor keys and moves a rectangle.
 * It also demonstrates a minimal finite state machine for animation states.
 */
export class PlayerController {
  private scene: Phaser.Scene;
  private sprite: Phaser.GameObjects.Rectangle;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private speed: number = 200;
  private state: 'idle' | 'walk' = 'idle';

  constructor(scene: Phaser.Scene, sprite: Phaser.GameObjects.Rectangle, cursors: Phaser.Types.Input.Keyboard.CursorKeys) {
    this.scene = scene;
    this.sprite = sprite;
    this.cursors = cursors;
  }

  update(delta: number) {
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    let vx = 0;
    let vy = 0;

    if (this.cursors.left?.isDown) {
      vx = -this.speed;
    } else if (this.cursors.right?.isDown) {
      vx = this.speed;
    }

    if (this.cursors.up?.isDown) {
      vy = -this.speed;
    } else if (this.cursors.down?.isDown) {
      vy = this.speed;
    }

    body.setVelocity(vx, vy);

    // Simple FSM for animation state (placeholder: change tint)
    if (vx !== 0 || vy !== 0) {
      if (this.state !== 'walk') {
        this.state = 'walk';
        this.sprite.setFillStyle(0x99ff99);
      }
    } else {
      if (this.state !== 'idle') {
        this.state = 'idle';
        this.sprite.setFillStyle(0x66ccff);
      }
    }
  }
}

// Game configuration
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#222222',
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [GameScene]
};

// Boot the game
window.addEventListener('load', () => {
  new Phaser.Game(config);
});