import { Scene } from 'phaser';

export class PlayerController {
  public ship: Phaser.GameObjects.Sprite;
  private scene: Scene;

  constructor(scene: Scene) {
    this.scene = scene;
  }

  create() {
    this.ship = this.scene.add.sprite(400, 300, 'ship'); // Example ship creation
    this.scene.input.on('pointerdown', this.handleInput, this); // Basic input handler
  }

  update(time: number, delta: number) {
    // TO DO: Implement movement logic based on input state
    // For now, a simple example of updating the ship's position
    if (this.scene.input.activePointer.x > this.ship.x) {
      this.ship.x += 2;
    } else if (this.scene.input.activePointer.x < this.ship.x) {
      this.ship.x -= 2;
    }
  }

  private handleInput(pointer: Phaser.Input.Pointer) {
    // TO DO: Enhance input handling (e.g., for direction, speed)
    console.log('Pointer Down', pointer.x, pointer.y);
  }
}