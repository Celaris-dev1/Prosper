import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Create a simple player rectangle.
    this.player = this.add.rectangle(400, 300, 40, 40, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input handling.
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Simple world bounds visual (optional).
    this.add.rectangle(400, 300, 800, 600).setStrokeStyle(2, 0xffffff).setDepth(-1);
  }

  update(_time: number, _delta: number) {
    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;

    // Reset velocity each frame.
    body.setVelocity(0);

    // Horizontal movement.
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    // Vertical movement.
    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }

    // Dodge roll (temporary invulnerability visualized by alpha change).
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey) && !this.isDodging) {
      this.isDodging = true;
      this.dodgeTimer = 200; // milliseconds
      this.player.setAlpha(0.5);
    }

    if (this.isDodging) {
      this.dodgeTimer -= delta;
      if (this.dodgeTimer <= 0) {
        this.isDodging = false;
        this.player.setAlpha(1);
      }
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private isDodging: boolean = false;
  private dodgeTimer: number = 0;

  constructor() {
    super('GameScene');
  }

  

  

  
}