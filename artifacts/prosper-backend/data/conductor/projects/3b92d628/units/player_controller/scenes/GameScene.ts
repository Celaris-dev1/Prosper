import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // No assets to load for this minimal setup, but this method is required.
    // In a real game, this would load spritesheets, images, audio, etc.
    console.log('GameScene preload');
  }

  create() {
    console.log('GameScene create');

    // Create ground platform
    this.ground = this.physics.add.staticGroup();
    this.ground.create(400, 580, 'ground').setScale(2, 0.5).refreshBody(); // Invisible ground
    // Make the ground visible for debugging
    const groundRect = this.add.rectangle(400, 580, 800, 50, 0x00ff00);
    this.ground.add(groundRect);
    groundRect.body!.setImmovable(true);
    groundRect.body!.allowGravity = false;

    // Create player rectangle
    this.player = this.physics.add.sprite(100, 450, 'player'); // 'player' is a placeholder texture key
    this.player.setCollideWorldBounds(true);
    this.player.setBounce(0.2); // A little bounce for fun

    // Set player size and color (since no texture is loaded)
    this.player.setSize(32, 32);
    this.player.setDisplaySize(32, 32);
    this.player.setTint(0x66ccff); // Blue color

    // Add a rectangle graphic to the player sprite for visual representation
    const playerGraphic = this.add.rectangle(0, 0, 32, 32, 0x66ccff);
    this.player.add(playerGraphic); // Add graphic as a child of the sprite

    // Add collision between player and ground
    this.physics.add.collider(this.player, this.ground);

    // Initialize cursor keys for input
    this.cursors = this.input.keyboard!.createCursorKeys();
  }

  update(_time: number, _delta: number) {
    // Player horizontal movement
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-160);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(160);
    } else {
      this.player.setVelocityX(0);
    }

    // Player jump
    if (this.cursors.up.isDown && this.player.body!.onFloor()) {
      this.player.setVelocityY(-450); // Jump force
    }
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private ground!: Phaser.Physics.Arcade.StaticGroup;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;

  constructor() {
    super('GameScene');
  }

  

  

  
}