import { PhaserShim } from '../phaser-shim';
import { PlayerController } from './player/controller';

export class BootScene extends PhaserShim.Scenes.Scene {
  preload() {
    // Load necessary assets here
  }

  create() {
    this.playerController = new PlayerController(this);
    // Continue with scene setup
  }

  update(time: number, delta: number) {
    this.playerController.update();
  }
}