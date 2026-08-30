import { Scene } from 'phaser';

export class PlayerController {
  public player: any; // Phaser.GameObjects.Sprite
  private scene: Scene;

  constructor(scene: Scene) {
    this.scene = scene;
    this.player = this.scene.physics.add.sprite(100, 100, 'player');
    this.scene.input.keyboard.createCursorKeys();
  }

  update(delta: number) {
    const cursors = this.scene.input.keyboard.cursorKeys;
    if (cursors.left.isDown) {
      this.player.setVelocityX(-200);
    } else if (cursors.right.isDown) {
      this.player.setVelocityX(200);
    } else {
      this.player.setVelocityX(0);
    }

    if (cursors.up.isDown && this.player.body.touching.down) {
      this.player.setVelocityY(-450);
    }
  }
}