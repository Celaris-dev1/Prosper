import Phaser from 'phaser';
import { PlayerController } from './main.js'; // PlayerController is exported from main.ts (compiled to .js)

export class GameScene extends Phaser.Scene {  preload() {
    // Load a simple pixel texture for the player (32x32 blue square)
    this.textures.generate('player', { data: ['1111111111111111'], pixelWidth: 2, pixelHeight: 2 });
    // Load a simple pixel texture for an enemy (red square)
    this.textures.generate('enemy', { data: ['1111111111111111'], pixelWidth: 2, pixelHeight: 2 });
  }

  create() {
    // Create player sprite
    this.player = this.add.rectangle(100, 100, 32, 32, 0x66ccff);
    this.player.setOrigin(0.5, 0.5);
    this.player.setDepth(1);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();

    // Player controller handles movement and simple animation state
    this.playerController = new PlayerController(this, this.player, this.cursors);

    // Simple enemy for collision demo
    const enemy = this.add.rectangle(300, 200, 32, 32, 0xcc6666);
    this.physics.add.existing(enemy);
    (enemy.body as Phaser.Physics.Arcade.Body).setImmovable(true);

    // Enable collisions between player and enemy
    this.physics.add.collider(this.player, enemy, () => {
      this.gameOver = true;
      this.scene.pause();
      this.add.text(this.cameras.main.centerX, this.cameras.main.centerY, 'Game Over', {
        fontSize: '48px',
        color: '#ff0000'
      }).setOrigin(0.5);
    });

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      fontSize: '18px',
      color: '#ffffff'
    }).setScrollFactor(0);

    // Camera follows the player
    this.cameras.main.startFollow(this.player, true, 0.08, 0.08);
    this.cameras.main.setBounds(0, 0, 2000, 2000);
    this.physics.world.setBounds(0, 0, 2000, 2000);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Update player movement via controller
    this.playerController.update(_delta);

    // Simple scoring: increase score over _time
    this.score += _delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private playerController!: PlayerController;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}