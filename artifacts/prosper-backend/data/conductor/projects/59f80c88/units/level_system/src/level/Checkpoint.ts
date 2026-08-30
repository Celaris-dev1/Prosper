import Phaser from 'phaser';

export class Checkpoint {
  x: number;
  y: number;
  active: boolean = false;
  private scene: Phaser.Scene;
  private marker: Phaser.GameObjects.Rectangle;

  constructor(scene: Phaser.Scene, x: number, y: number) {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.marker = scene.add.rectangle(x, y, 20, 20, 0xffaa00);
    scene.physics.add.existing(this.marker, true);
  }

  activate(): void {
    this.active = true;
    this.marker.setFillStyle(0x00ff00);
  }

  deactivate(): void {
    this.active = false;
    this.marker.setFillStyle(0xffaa00);
  }

  getBounds(): Phaser.Geom.Rectangle {
    return this.marker.getBounds();
  }

  destroy(): void {
    this.marker.destroy();
  }
}