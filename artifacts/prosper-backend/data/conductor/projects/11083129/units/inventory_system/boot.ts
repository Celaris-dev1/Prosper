import Phaser from 'phaser';
import { Inventory, Item } from './inventory.js';

/**
 * Main game scene demonstrating basic movement and inventory interaction.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Load a simple placeholder sprite (a 32x32 white square)
    this.load.image('player', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAQAAADZc7J/AAAAFklEQVR42mNk+M9Qz0AEYBxVSFIAABcAAf+XK6EAAAAASUVORK5CYII=');
  }

  create() {
    // Create player sprite
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();

    // Simple score text
    this.add.text(10, 10, 'Score: 0', { fontSize: '16px', color: '#fff' }).setDepth(1);
    this.score = 0;
    this.gameOver = false;

    // Initialize inventory with a sample item
    this.inventory = new Inventory(10);
    const potion: Item = { id: 'potion', name: 'Health Potion', maxStack: 5 };
    this.inventory.addItem(potion, 3);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }

    // Simple scoring: increase score over time
    this.score += delta * 0.01;
    const scoreText = this.children.getByName('scoreText') as Phaser.GameObjects.Text;
    if (scoreText) {
      scoreText.setText('Score: ' + Math.floor(this.score));
    }

    // Example interaction: press SPACE to consume a potion if available
    if (Phaser.Input.Keyboard.JustDown(this.cursors.space!)) {
      const potionId = 'potion';
      const removed = this.inventory.removeItem(potionId, 1);
      if (removed) {
        console.log('Consumed a health potion!');
      } else {
        console.log('No potions left.');
      }
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private inventory!: Inventory;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}

// Game configuration and launch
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

new Phaser.Game(config);