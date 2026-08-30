import Phaser from '../../phaser-shim';
import PlayerController from '../player-controller';

export default class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    this.player = this.add.image(400, 300, 'player');
    this.controller = new PlayerController(this, this.player);
  }

  update(_time: number, _delta: number) {
    this.controller.update();
  }

  private player: any;
  private controller: PlayerController;

  constructor() {
    super('GameScene');
  }

  

  
}