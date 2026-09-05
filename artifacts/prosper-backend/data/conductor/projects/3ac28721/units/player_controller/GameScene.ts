// GameScene.ts
import Phaser from './phaser-shim.js';
import Player from './src/entities/Player.js';

export default class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
        this.cameras.main.setBackgroundColor('#000000');
        this.player = new Player(this, 400, 300);
    }

  update(_time: number, _delta: number) {
        this.player.update(_delta);
    }

    private player!: Player;

    constructor() {
        super('GameScene');
    }

    

    
}