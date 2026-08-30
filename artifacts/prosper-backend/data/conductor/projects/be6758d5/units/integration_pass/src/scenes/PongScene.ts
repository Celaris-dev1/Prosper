import Phaser from 'phaser';

export default class PongScene extends Phaser.Scene {  preload() {
    // Generate a white 1x1 texture for ball and paddles
    this.textures.generate('white', { data: ['0xffffff'], frameWidth: 1, frameHeight: 1 });
  }

  create() {
    // Ball
    this.ball = this.physics.add.image(400, 300, 'white');
    this.ball.setDisplaySize(20, 20);
    this.ball.setCollideWorldBounds(true);
    this.ball.setBounce(1, 1);
    this.ball.setVelocity(200, 150);

    // Left paddle
    this.leftPaddle = this.physics.add.image(30, 300, 'white');
    this.leftPaddle.setDisplaySize(20, 100);
    this.leftPaddle.setImmovable(true);
    this.leftPaddle.setCollideWorldBounds(true);

    // Right paddle
    this.rightPaddle = this.physics.add.image(770, 300, 'white');
    this.rightPaddle.setDisplaySize(20, 100);
    this.rightPaddle.setImmovable(true);
    this.rightPaddle.setCollideWorldBounds(true);

    // Collisions
    this.physics.add.collider(this.ball, this.leftPaddle);
    this.physics.add.collider(this.ball, this.rightPaddle);

    // Keyboard input
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.keysW = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keysS = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
  }

  update(_time: number, _delta: number) {
    // Left paddle movement (W/S)
    if (this.keysW.isDown) {
      this.leftPaddle.setVelocityY(-300);
    } else if (this.keysS.isDown) {
      this.leftPaddle.setVelocityY(300);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Right paddle movement (Arrow Up/Down)
    if (this.cursors.up.isDown) {
      this.rightPaddle.setVelocityY(-300);
    } else if (this.cursors.down.isDown) {
      this.rightPaddle.setVelocityY(300);
    } else {
      this.rightPaddle.setVelocityY(0);
    }
  }

  private ball!: Phaser.Physics.Arcade.Image;
  private leftPaddle!: Phaser.Physics.Arcade.Image;
  private rightPaddle!: Phaser.Physics.Arcade.Image;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keysW!: Phaser.Input.Keyboard.Key;
  private keysS!: Phaser.Input.Keyboard.Key;

  constructor() {
    super('PongScene');
  }

  

  

  
}