export class PlayerController {
  constructor(scene, player) {
    this.scene = scene;
    this.player = player;
    this.speed = 200;
    this.jumpVelocity = -400;
  }

  update(cursors, delta) {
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