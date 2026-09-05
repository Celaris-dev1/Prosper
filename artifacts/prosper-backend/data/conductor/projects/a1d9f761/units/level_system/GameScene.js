import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_background_layer', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.image('hint_platform_tile', 'asset_manifest/assets/downloaded/hint_platform_tile/platform-fortified.png');
  }

  create() {
    // Ground
    const ground = this.add.rectangle(400, 580, 800, 40, 0x654321);
    this.physics.add.existing(ground, true); // true = static body

    // Player
    this.player = this.add.rectangle(100, 500, 32, 48, 0x66ccff);
    this.physics.add.existing(this.player);
    const playerBody = this.player.body;
    playerBody.setCollideWorldBounds(true);
    playerBody.setGravityY(300);
    this.physics.add.collider(this.player, ground);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // State
    this.jumpCount = 0;
    this.maxJumps = 2; // double jump
    this.isSliding = false;

    // Score
    this.score = 0;
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '20px',
      color: '#ffffff'
    });
  }

  update(_time: number, _delta: number) {
    const playerBody = this.player.body;

    // Jump / double‑jump
    if (Phaser.Input.Keyboard.JustDown(this.cursors.up) && this.jumpCount < this.maxJumps) {
      playerBody.setVelocityY(-400);
      this.jumpCount++;
    }

    // Reset jump count when touching ground
    if (playerBody.blocked.down) {
      this.jumpCount = 0;
    }

    // Slide (down key)
    if (this.cursors.down.isDown) {
      if (!this.isSliding) {
        playerBody.setSize(32, 24);
        playerBody.offset.y = 24;
        this.isSliding = true;
      }
    } else {
      if (this.isSliding) {
        playerBody.setSize(32, 48);
        playerBody.offset.y = 0;
        this.isSliding = false;
      }
    }

    // Simple scoring over _time
    this.score += _delta / 1000;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  constructor() {
    super('GameScene');
  }

  

  

  
}