import Phaser from '../phaser-shim';

export default class PlayerController {
  private scene: Phaser.Scene;
  private sprite: any;
  private cursors: any;

  constructor(scene: Phaser.Scene, sprite: any) {
    this.scene = scene;
    this.sprite = sprite;
    this.cursors = scene.input.keyboard.addKeys('W,A,S,D');
  }

  update() {
    const speed = 200;
    if (this.cursors.A.isDown) {
      this.sprite.x -= speed * 0.016;
    }
    if (this.cursors.D.isDown) {
      this.sprite.x += speed * 0.016;
    }
    if (this.cursors.W.isDown) {
      this.sprite.y -= speed * 0.016;
    }
    if (this.cursors.S.isDown) {
      this.sprite.y += speed * 0.016;
    }
  }
}