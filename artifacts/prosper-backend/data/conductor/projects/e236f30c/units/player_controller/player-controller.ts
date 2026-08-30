import Phaser from 'phaser';

export class PlayerController {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Sprite;
  private cursors: Phaser.Input.Keyboard.CursorKeys;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.cursors = scene.input.keyboard.createCursorKeys();
  }

  create() {
    this.player = this.scene.physics.add.sprite(100, 100, 'player'); // Assume 'player' asset is loaded
    this.scene.physics.world.enableBody(this.player);
  }

  update(time: number, delta: number) {
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-200);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(200);
    } else {
      this.player.setVelocityX(0);
    }

    if (this.cursors.up.isDown) {
      this.player.setVelocityY(-200);
    } else if (this.cursors.down.isDown) {
      this.player.setVelocityY(200);
    } else {
      this.player.setVelocityY(0);
    }
  }
}