import { Player } from '../models/player.model';
import { PhaserShim } from '../../phaser-shim';

export class PlayerController {
  private player: Player;
  private scene: PhaserShim.Scenes.Scene;

  constructor(scene: PhaserShim.Scenes.Scene) {
    this.scene = scene;
    this.player = new Player(this.scene);
  }

  update() {
    this.player.update();
  }
}