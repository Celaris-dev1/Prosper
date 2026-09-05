import Phaser from 'phaser';

interface InventoryItem {
  id: string;
  name: string;
  quantity: number;
  maxStack: number;
}

export class GameScene extends Phaser.Scene {  preload() {
    // Load a simple pixel texture for the player
    this.textures.generate('player-pixel', { data: ['#66ccff'], pixelWidth: 1, pixelHeight: 1 });
  }

  create() {
    // Player rectangle
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '16px', color: '#ffffff' });

    // Simple loot drop on space key
    this.input.keyboard.on('keydown-SPACE', () => {
      const loot: InventoryItem = {
        id: 'potion',
        name: 'Health Potion',
        quantity: 1,
        maxStack: 5
      };
      this.addToInventory(loot);
    });
  }

  update(_time: number, _delta: number) {
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-this.speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(this.speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-this.speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(this.speed);
    }

    // Simple scoring: increase score over time while moving
    if (body.velocity.length() > 0) {
      this.score += delta * 0.01;
      this.scoreText.setText('Score: ' + Math.floor(this.score));
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private speed: number = 200;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private inventory: Map<string, InventoryItem> = new Map();

  constructor() {
    super('GameScene');
  }

  

  

  

  private addToInventory(item: InventoryItem) {
    const existing = this.inventory.get(item.id);
    if (existing) {
      const total = existing.quantity + item.quantity;
      existing.quantity = Math.min(total, existing.maxStack);
    } else {
      this.inventory.set(item.id, { ...item });
    }
    console.log('Inventory:', Array.from(this.inventory.values()));
  }
}