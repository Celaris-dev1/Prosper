import Phaser from 'phaser';
import PlayerController from './PlayerController.js';

class Game extends Phaser.Game {
  constructor() {
    super({
      type: Phaser.CANVAS,
      parent: 'game',
      width: 800,
      height: 600,
      scene: [PlayerController],
      physics: {
        default: 'arcade',
        arcade: {
          gravity: { y: 300 },
          debug: false
        }
      }
    });
  }
}

export default Game;