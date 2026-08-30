import Phaser from 'phaser';

export class PlayerController {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Rectangle & { body: Phaser.Physics.Arcade.Body };
  private speed: number = 200;
  private jumpVelocity: number = -400;

  constructor(scene: Phaser.Scene, player: Phaser.GameObjects.Rectangle & { body: Phaser.Physics.Arcade.Body }) {
    this.scene = scene;
    this.player = player;
  }

  update(cursors: Phaser.Types.Input.Keyboard.CursorKeys, delta: number): void {
    const body = this.player.body;
    // Horizontal movement
    if (cursors.left.isDown) {
      body.setVelocityX(-this.speed);
    } else if (cursors.right.isDown) {
      body.setVelocityX(this.speed);
    } else {
      body.setVelocityX(0);
    }

    // Jump
    if (cursors.up.isDown && body.touching.down) {
      body.setVelocityY(this.jumpVelocity);
    }
  }
}